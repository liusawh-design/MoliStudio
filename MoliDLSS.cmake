add_executable(MoliDLSS "${CMAKE_CURRENT_LIST_DIR}/firstpass.cpp")
target_compile_features(MoliDLSS PRIVATE cxx_std_20)
target_compile_definitions(MoliDLSS PRIVATE NOMINMAX WIN32_LEAN_AND_MEAN)
target_compile_options(MoliDLSS PRIVATE /utf-8)
target_link_libraries(MoliDLSS PRIVATE veyra_engine)

