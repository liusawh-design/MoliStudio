# Adapted for Moli from OpenImagingLab/FlashVSR 0d403ee (Apache-2.0).
from wan import WanModel, sinusoidal_embedding_1d, precompute_freqs_cis_3d
from utils import Causal_LQ4x_Proj
from TCDecoder import build_tcdecoder
from typing import Tuple, Optional
import torch
from safetensors.torch import load_file

def _calc_mean_std(feat: torch.Tensor, eps: float = 1e-5) -> Tuple[torch.Tensor, torch.Tensor]:
    assert feat.dim() == 4, 'feat 必须是 (N, C, H, W)'
    N, C = feat.shape[:2]
    var = feat.view(N, C, -1).var(dim=2, unbiased=False) + eps
    std = var.sqrt().view(N, C, 1, 1)
    mean = feat.view(N, C, -1).mean(dim=2).view(N, C, 1, 1)
    return mean, std


def _adain(content_feat: torch.Tensor, style_feat: torch.Tensor) -> torch.Tensor:
    assert content_feat.shape[:2] == style_feat.shape[:2], "ADAIN: N、C 必须匹配"
    size = content_feat.size()
    style_mean, style_std = _calc_mean_std(style_feat)
    content_mean, content_std = _calc_mean_std(content_feat)
    normalized = (content_feat - content_mean.expand(size)) / content_std.expand(size)
    return normalized * style_std.expand(size) + style_mean.expand(size)


# -----------------------------
# 小波式模糊与分解/重构（ColorCorrector 用）
# -----------------------------
def model_fn_wan_video(
    dit: WanModel,
    x: torch.Tensor,
    timestep: torch.Tensor,
    context: torch.Tensor,
    tea_cache: Optional[object] = None,
    use_unified_sequence_parallel: bool = False,
    LQ_latents: Optional[torch.Tensor] = None,
    is_full_block: bool = False,
    is_stream: bool = False,
    pre_cache_k: Optional[list[torch.Tensor]] = None,
    pre_cache_v: Optional[list[torch.Tensor]] = None,
    topk_ratio: float = 2.0,
    kv_ratio: float = 3.0,
    cur_process_idx: int = 0,
    t_mod : torch.Tensor = None,
    t : torch.Tensor = None,
    local_range: int = 9,
    **kwargs,
):
    # patchify
    x, (f, h, w) = dit.patchify(x)

    win = (2, 8, 8)
    seqlen = f // win[0]
    local_num = seqlen
    window_size = win[0] * h * w // 128
    square_num = window_size * window_size
    topk = int(square_num * topk_ratio) - 1
    kv_len = int(kv_ratio)

    # RoPE 位置（分段）
    if cur_process_idx == 0:
        freqs = torch.cat([
            dit.freqs[0][:f].view(f, 1, 1, -1).expand(f, h, w, -1),
            dit.freqs[1][:h].view(1, h, 1, -1).expand(f, h, w, -1),
            dit.freqs[2][:w].view(1, 1, w, -1).expand(f, h, w, -1)
        ], dim=-1).reshape(f * h * w, 1, -1).to(x.device)
    else:
        freqs = torch.cat([
            dit.freqs[0][4 + cur_process_idx*2:4 + cur_process_idx*2 + f].view(f, 1, 1, -1).expand(f, h, w, -1),
            dit.freqs[1][:h].view(1, h, 1, -1).expand(f, h, w, -1),
            dit.freqs[2][:w].view(1, 1, w, -1).expand(f, h, w, -1)
        ], dim=-1).reshape(f * h * w, 1, -1).to(x.device)

    # TeaCache（默认不启用）
    tea_cache_update = tea_cache.check(dit, x, t_mod) if tea_cache is not None else False

    # 统一序列并行（此处默认关闭）
    if use_unified_sequence_parallel:
        import torch.distributed as dist
        from xfuser.core.distributed import (get_sequence_parallel_rank,
                                             get_sequence_parallel_world_size,
                                             get_sp_group)
        if dist.is_initialized() and dist.get_world_size() > 1:
            x = torch.chunk(x, get_sequence_parallel_world_size(), dim=1)[get_sequence_parallel_rank()]

    # Block 堆叠
    if tea_cache_update:
        x = tea_cache.update(x)
    else:
        for block_id, block in enumerate(dit.blocks):
            if LQ_latents is not None and block_id < len(LQ_latents):
                x = x + LQ_latents[block_id]
            x, last_pre_cache_k, last_pre_cache_v = block(
                x, context, t_mod, freqs, f, h, w,
                local_num, topk,
                block_id=block_id,
                kv_len=kv_len,
                is_full_block=is_full_block,
                is_stream=is_stream,
                pre_cache_k=pre_cache_k[block_id] if pre_cache_k is not None else None,
                pre_cache_v=pre_cache_v[block_id] if pre_cache_v is not None else None,
                local_range = local_range,
            )
            if pre_cache_k is not None: pre_cache_k[block_id] = last_pre_cache_k
            if pre_cache_v is not None: pre_cache_v[block_id] = last_pre_cache_v

    x = dit.head(x, t)
    if use_unified_sequence_parallel:
        import torch.distributed as dist
        from xfuser.core.distributed import get_sp_group
        if dist.is_initialized() and dist.get_world_size() > 1:
            x = get_sp_group().all_gather(x, dim=1)
    x = dit.unpatchify(x, (f, h, w))
    return x, pre_cache_k, pre_cache_v


class Flash:
    @torch.inference_mode()
    def __init__(self, folder):
        self.device="cuda"
        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
            raise RuntimeError("FlashVSR 1.1 需要支持 BF16 的 NVIDIA 显卡")
        dtype=torch.bfloat16
        def read(name):
            return torch.load(folder/name,map_location="cpu",weights_only=True)
        with torch.device("meta"):
            dit=WanModel(1536,16,8960,16,4096,256,1e-6,(1,2,2),12,30)
            proj=Causal_LQ4x_Proj(in_dim=3,out_dim=1536,layer_num=1)
        dit.freqs=precompute_freqs_cis_3d(128)
        dit.load_state_dict(load_file(folder/"diffusion_pytorch_model_streaming_dmd.safetensors"),strict=True,assign=True)
        proj.load_state_dict(read("LQ_proj_in.ckpt"),strict=True,assign=True)
        dit.LQ_proj_in=proj
        self.dit=dit.to("cuda",dtype=dtype).eval()
        self.TCDecoder=build_tcdecoder(new_latent_channels=784).eval()
        missing,extra=self.TCDecoder.load_state_dict(read("TCDecoder.ckpt"),strict=False)
        if missing or extra:
            print("TCDecoder keys", missing[:4],extra[:4],flush=True)
            if any("decoder" in k for k in missing):
                raise RuntimeError("TCDecoder 权重不完整")
        dit.reinit_cross_kv(read("posi_prompt.pth").to("cuda",dtype=dtype))
        self.timestep=torch.tensor([1000.],device="cuda",dtype=dtype)
        self.t=dit.time_embedding(sinusoidal_embedding_1d(dit.freq_dim,self.timestep))
        self.t_mod=dit.time_projection(self.t).unflatten(1,(6,dit.dim))

    @torch.inference_mode()
    def run(self, rgb, tick):
        num_frames,height,width,_=rgb.shape
        assert num_frames>=25 and num_frames%8==1 and height%128==width%128==0
        LQ_video=torch.from_numpy(rgb).permute(3,0,1,2).unsqueeze(0).to("cuda",dtype=torch.bfloat16).div_(127.5).sub_(1)
        latents=torch.randn((1,16,(num_frames-1)//4,height//8,width//8),device="cuda",dtype=torch.bfloat16,generator=torch.Generator(device="cuda").manual_seed(0))
        is_full_block,topk_ratio,kv_ratio,local_range=False,2*768*1280/(height*width),3,11
        process_total_num = (num_frames - 1) // 8 - 2
        is_stream = True

        # 清理可能存在的 LQ_proj_in cache
        if hasattr(self.dit, "LQ_proj_in"):
            self.dit.LQ_proj_in.clear_cache()

        self.TCDecoder.clean_mem()
        LQ_pre_idx = 0
        LQ_cur_idx = 0
        frames_total = []

        with torch.no_grad():
            for cur_process_idx in range(process_total_num):
                if cur_process_idx == 0:
                    pre_cache_k = [None] * len(self.dit.blocks)
                    pre_cache_v = [None] * len(self.dit.blocks)
                    LQ_latents = None
                    inner_loop_num = 7
                    for inner_idx in range(inner_loop_num):
                        cur = self.dit.LQ_proj_in.stream_forward(
                            LQ_video[:, :, max(0, inner_idx*4-3):(inner_idx+1)*4-3, :, :].to(self.device)
                        ) if LQ_video is not None else None
                        if cur is None:
                            continue
                        if LQ_latents is None:
                            LQ_latents = cur
                        else:
                            for layer_idx in range(len(LQ_latents)):
                                LQ_latents[layer_idx] = torch.cat([LQ_latents[layer_idx], cur[layer_idx]], dim=1)
                    LQ_cur_idx = (inner_loop_num-1)*4-3
                    cur_latents = latents[:, :, :6, :, :]
                else:
                    LQ_latents = None
                    inner_loop_num = 2
                    for inner_idx in range(inner_loop_num):
                        cur = self.dit.LQ_proj_in.stream_forward(
                            LQ_video[:, :, cur_process_idx*8+17+inner_idx*4:cur_process_idx*8+21+inner_idx*4, :, :].to(self.device)
                        ) if LQ_video is not None else None
                        if cur is None:
                            continue
                        if LQ_latents is None:
                            LQ_latents = cur
                        else:
                            for layer_idx in range(len(LQ_latents)):
                                LQ_latents[layer_idx] = torch.cat([LQ_latents[layer_idx], cur[layer_idx]], dim=1)
                    LQ_cur_idx = cur_process_idx*8+21+(inner_loop_num-2)*4
                    cur_latents = latents[:, :, 4+cur_process_idx*2:6+cur_process_idx*2, :, :]

                # 推理（无 motion_controller / vace）
                noise_pred_posi, pre_cache_k, pre_cache_v = model_fn_wan_video(
                    self.dit,
                    x=cur_latents,
                    timestep=self.timestep,
                    context=None,
                    tea_cache=None,
                    use_unified_sequence_parallel=False,
                    LQ_latents=LQ_latents,
                    is_full_block=is_full_block,
                    is_stream=is_stream,
                    pre_cache_k=pre_cache_k,
                    pre_cache_v=pre_cache_v,
                    topk_ratio=topk_ratio,
                    kv_ratio=kv_ratio,
                    cur_process_idx=cur_process_idx,
                    t_mod=self.t_mod,
                    t=self.t,
                    local_range = local_range,
                )

                # 更新 latent
                cur_latents = cur_latents - noise_pred_posi
                # Decode
                cur_LQ_frame = LQ_video[:,:,LQ_pre_idx:LQ_cur_idx,:,:].to(self.device)
                cur_frames = self.TCDecoder.decode_video(cur_latents.transpose(1, 2),parallel=False, show_progress_bar=False, cond=LQ_video[:,:,LQ_pre_idx:LQ_cur_idx,:,:].to(self.device)).transpose(1, 2).mul_(2).sub_(1)


                result=_adain(cur_frames[0].transpose(0,1).contiguous().float(),cur_LQ_frame[0].transpose(0,1).contiguous().float())
                if not torch.isfinite(result).all():
                    raise RuntimeError("FlashVSR 计算异常")
                frames_total.append(result.clamp_(-1,1).add_(1).mul_(127.5).round_().byte().permute(0,2,3,1).cpu())
                tick((cur_process_idx+1)/process_total_num)
                LQ_pre_idx=LQ_cur_idx
        self.TCDecoder.clean_mem()
        self.dit.LQ_proj_in.clear_cache()
        return torch.cat(frames_total,dim=0).numpy()
