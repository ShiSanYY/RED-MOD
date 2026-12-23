A expected_args[7]{};unsigned cache_calls{};bool native_cache{};
__attribute__((noinline,optnone)) A cache_fixture(A a,A b,A c,A d,A e,A f,A g){
 A args[]={a,b,c,d,e,f,g};CHECK(!std::memcmp(args,expected_args,sizeof(args)));++cache_calls;
 native_cache=false;SetLastError(1234);return 0x123456789abcde00;
}
