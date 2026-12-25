// Moli offline DLSS-NR first pass. Based on Veyra 2.2.1 export probe, GPLv3.
#include "veyra/engine/VideoExportJob.h"

#include <atomic>
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <string>
#include "veyra/sink/VideoEncoder.h"


#include "veyra/Log.h"
#include <filesystem>
int wmain(int argc,wchar_t** argv){
    using namespace veyra::engine;
    if(argc!=4 || std::filesystem::exists(argv[2]) || std::filesystem::exists(argv[3])) return 2;
    auto& logger=veyra::Logger::instance();
    if(!logger.openFile(argv[3]))return 3;
    logger.setConsoleEnabled(false);
    EnhancementSettings settings;
    settings.nr=true;settings.sr=false;
    settings.nrHoldStrength=0.55f;
    settings.nrRuntime=NrRuntime::NvidiaOriginal;
    settings.nrPolicy=veyra::pipeline::NrSizePolicy::Native;
    settings.multiplier=1;
    auto opt=PlayerOptions::from(settings);
    opt.exportMedia.audio.policy=ExportTrackPolicy::None;
    opt.exportMedia.subtitles.policy=ExportTrackPolicy::None;
    opt.exportRateControl=veyra::sink::ExportRateControl::Vbr;
    opt.settings.exportBitrateMbps=120;
    std::atomic<bool> cancel{false};
    double prev=-1;
    const bool ok=exportVideo(argv[1],argv[2],opt,true,cancel,
        [&](double progress,const std::wstring& msg){
            if(progress<prev+0.002 && progress<.99)return;
            std::printf("%.5f\n",progress);std::fflush(stdout);prev=progress;
        },0);
    logger.flush();logger.closeFile();return ok?0:1;
}
