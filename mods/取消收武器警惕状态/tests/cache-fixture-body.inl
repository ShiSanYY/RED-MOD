    auto installed=safetyhook::InlineHook::create(reinterpret_cast<void*>(&cache_fixture),reinterpret_cast<void*>(&on_evaluate),safetyhook::InlineHook::StartDisabled);CHECK(installed);
    original_evaluate=installed->original<Evaluate>();CHECK(installed->enable());
    expected_args[0]=A(&span);expected_args[1]=holder.addr();expected_args[2]=A(&channel);expected_args[4]=A(&cursor);expected_args[5]=0x12345678;expected_args[6]=0x98765432;
    volatile Evaluate dispatch=&cache_fixture;
    for(unsigned i=0;i<3000;++i){expected_args[3]=i%2; // normal and cached native branches share this return wrapper
      auto value=dispatch(expected_args[0],expected_args[1],expected_args[2],expected_args[3],expected_args[4],expected_args[5],expected_args[6]);
      CHECK(value==0x123456789abcde01&&!native_cache&&GetLastError()==1234);
    }
    CHECK(cache_calls==3000);CHECK(installed->disable());
