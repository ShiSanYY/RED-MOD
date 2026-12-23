#include "runtime.hpp"
#include <functional>
#include <iostream>
#include <limits>
#include <vector>

using namespace meditation;
void check(bool test, const char* message) { if (!test) throw std::runtime_error(message); }
Capabilities supported(bool direct = true) {
    Capabilities c{true,true,true,true,true,true,direct,true,true,true};
    c.paired_dance_camera=c.pose_camera_follow=true; c.ready_dance_pairs=0x1f; return c;
}
Frame ready() { return {0,true,true,true,true,true,1,Combat::Peaceful,false,false}; }
void finish(Controller& controller, double now=0) { controller.complete({controller.desired().operation,true},now); }
void enter(Controller& c, Frame& f) { f.enter_down=true; c.tick(f); f.enter_down=false; c.tick(f); finish(c); finish(c); finish(c); }
const char* defaults = "[Keys]\nEnterMeditation=F11\nAccelerate=Space\nExitDirections=W,A,S,D,Up,Left,Down,Right\n";

int main(int argc, char** argv) {
    if (argc != 2) { std::cerr << "Pass an explicit test-output directory\n"; return 2; }
    const std::filesystem::path output = argv[1];
    std::filesystem::create_directories(output);
    std::vector<std::pair<const char*,std::function<void()>>> tests;
    tests.push_back({"native entry, hold 5x, release 1x, protected exit and cleanup", []{
        Controller c(supported()); auto f=ready(); enter(c,f);
        check(c.desired().phase==Phase::Seated,"not seated");
        f.accelerate_down=true;
        auto d=c.tick(f); check(d.speed==5 && d.protect_player && d.lock_actions,"hold failed");
        f.accelerate_down=false; check(c.tick(f).speed==1,"release failed");
        f.direction_down=true; f.accelerate_down=true; d=c.tick(f);
        check(d.phase==Phase::StandUp && d.speed==1 && d.protect_player,"exit not protected");
        check(!d.loop_seated_pose,"loop intent retained after exit");
        finish(c); check(c.desired().restore_owned_effects,"cleanup not requested");
        finish(c); check(c.desired().phase==Phase::Idle,"cleanup not acknowledged");
    }});
    tests.push_back({"fallback preserves ordering and rejects early acceleration", []{
        Controller c(supported(false)); auto f=ready(); f.enter_down=true; f.accelerate_down=true;
        c.tick(f);
        for(auto phase:{Phase::SwordDance,Phase::ReleaseDanceCamera,Phase::FadeOut,Phase::SetSeatedPose,Phase::FadeIn}) {
            auto d=c.desired(); check(d.phase==phase && d.speed==1 && d.protect_player,"bad fallback stage"); finish(c);
        }
        check(c.tick(f).speed==5 && c.desired().phase==Phase::Seated,"held toggle repeated");
    }});
    tests.push_back({"combat unknown or fighting blocks entry", []{
        for(auto combat:{Combat::Unknown,Combat::Fighting}) {
            Controller c(supported()); auto f=ready(); f.combat=combat; f.enter_down=true;
            check(c.tick(f).phase==Phase::Idle,"unsafe entry");
        }
    }});
    tests.push_back({"missing backend capabilities refuse activation", []{
        std::vector<Capabilities> configurations{Capabilities{}};
        for(int i=0;i<13;i++) {
            auto cap=supported();
            switch(i){case 0:cap.combat=false;break;case 1:cap.invulnerability=false;break;
            case 2:cap.global_speed=false;break;case 3:cap.input_lock=false;break;
            case 4:cap.pose=false;break;case 5:cap.stand_up=false;break;
            case 6:cap.restore=false;break;case 7:cap.sit_down=false;cap.fade=false;break;
            case 8:cap.sword_dance=false;break;case 9:cap.paired_dance_camera=false;break;
            case 10:cap.pose_camera_follow=false;break;case 11:cap.ready_dance_pairs=0;break;
            case 12:cap.ready_dance_pairs=0x80;break;}
            configurations.push_back(cap);
        }
        for(auto cap:configurations){Controller c(cap); auto f=ready(); f.enter_down=true; check(c.tick(f).phase==Phase::Idle,"unverified bridge enabled");}
    }});
    tests.push_back({"unsafe entry states and held key do not defer activation", []{
        for(int i=0;i<6;i++) {
            Controller c(supported());auto f=ready();f.enter_down=true;
            switch(i){case 0:f.grounded=false;break;case 1:f.alive=false;break;case 2:f.player_valid=false;break;
                case 3:f.focused=false;break;case 4:f.gameplay=false;break;case 5:f.combat=Combat::Fighting;break;}
            check(c.tick(f).phase==Phase::Idle,"unsafe entry allowed");
            f=ready();f.enter_down=true;check(c.tick(f).phase==Phase::Idle,"deferred activation");
        }
    }});
    tests.push_back({"opt-out focus loss, menus, death, actor loss and load restore immediately", []{
        for(int i=0;i<5;i++) {
            Controller c(supported());auto f=ready();enter(c,f);f.accelerate_down=true;c.tick(f);
            switch(i){case 0:f.focused=false;f.allow_background_playback=false;break;case 1:f.gameplay=false;break;case 2:f.alive=false;break;
                case 3:f.player_valid=false;break;case 4:++f.world_generation;break;}
            auto d=c.tick(f);check(d.speed==1 && d.restore_owned_effects,"accelerated after interruption");
        }
    }});
    tests.push_back({"combat beginning after entry retains protection", []{
        Controller c(supported());auto f=ready();enter(c,f);f.combat=Combat::Fighting;
        auto d=c.tick(f);check(d.phase==Phase::Seated && d.protect_player,"combat removed protection");
    }});
    tests.push_back({"stale completions cannot finish a newer operation", []{
        Controller c(supported(false));auto f=ready();f.enter_down=true;c.tick(f);
        auto old=c.desired().operation;finish(c);c.complete({old,true},0);
        check(c.desired().phase==Phase::ReleaseDanceCamera,"stale completion accepted");
        c.cancel(0);c.complete({old,true},0);check(c.desired().phase==Phase::Restore,"stale event escaped cleanup");
    }});
    tests.push_back({"animation failure and timeout initiate cleanup", []{
        Controller c(supported());auto f=ready();f.enter_down=true;c.tick(f);
        c.complete({c.desired().operation,false},0);check(c.desired().restore_owned_effects,"failed animation not cleaned");
        finish(c);f.enter_down=false;c.tick(f);f.enter_down=true;c.tick(f);
        f.real_seconds=31;f.enter_down=false;check(c.tick(f).phase==Phase::Restore,"timeout ignored");
        f.real_seconds=35;check(c.tick(f).phase==Phase::Fault,"cleanup timeout not surfaced");
        check(c.desired().restore_owned_effects,"fault abandoned cleanup");finish(c,35);
        check(c.desired().phase==Phase::Idle,"fault could not recover");
    }});
    tests.push_back({"cancel during every fallback transition keeps speed normal", []{
        for(int step=0;step<5;step++) {
            Controller c(supported(false));auto f=ready();f.enter_down=true;c.tick(f);
            for(int j=0;j<step;j++)finish(c);
            c.cancel(f.real_seconds);f.accelerate_down=true;
            auto d=c.tick(f);check(d.restore_owned_effects && d.speed==1,"transition cancellation failed");
        }
    }});
    tests.push_back({"INI accepts case, BOM, CRLF and comments", []{
        auto keys=parse_config("\xef\xbb\xbf; test\r\n[Keys]\r\nToggleMeditation = f7 ; test\r\nAccelerate = space\r\n");
        check(keys==Keys{},"defaults changed");check(parse_key("f24")==0x87,"F24 incorrect");
    }});
    tests.push_back({"invalid or backwards clock restores without disabling cleanup timeout", []{
        for(double invalid:{-1.0,std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity()}) {
            Controller c(supported());auto f=ready();enter(c,f);f.accelerate_down=true;c.tick(f);
            f.real_seconds=invalid;auto d=c.tick(f);check(d.speed==1 && d.restore_owned_effects,"bad clock did not restore");
            f.real_seconds=4;check(c.tick(f).phase==Phase::Fault,"bad clock broke cleanup timeout");
        }
    }});
    tests.push_back({"invalid, partial, duplicate and oversized INI rejected", []{
        for(const auto& text:std::vector<std::string>{"", "[Keys]\nToggleMeditation=F11", "[Keys]\nToggleMeditation=F11\nAccelerate=F11", "[Keys]\nToggleMeditation=F25\nAccelerate=Space", std::string(defaults)+"ToggleMeditation=F8",std::string(16385,'a')}) {
            bool rejected=false;try{parse_config(text);}catch(const std::exception&){rejected=true;}
            check(rejected,"invalid configuration accepted");
        }
    }});
    tests.push_back({"configuration reload retains good data after malformed save", [&]{
        auto path=output/"reload.ini"; {std::ofstream file(path);file<<defaults;}
        ConfigFile c(path);c.poll(0);check(c.valid(),"valid config rejected");
        {std::ofstream file(path);file<<"[Keys]\nToggleMeditation=F8\nAccelerate=G\n";}
        check(c.poll(1) && c.keys().enter==0x77,"reload not applied");
        {std::ofstream file(path);file<<"[Keys]";}
        check(!c.poll(2) && c.keys().enter==0x77 && !c.error().empty(),"bad save destroyed good config");
    }});
    tests.push_back({"live rebind cancels 5x and suppresses newly held toggle", [&]{
        auto path=output/"runtime.ini";{std::ofstream file(path);file<<defaults;}
        Runtime runtime(path,supported());auto frame=ready();std::array<bool,256> keys{};
        keys[0x7a]=true;auto d=runtime.tick(frame,keys);runtime.complete({d.operation,true},0);
        d=runtime.tick(frame,keys);runtime.complete({d.operation,true},0);
        d=runtime.tick(frame,keys);runtime.complete({d.operation,true},0);
        keys[0x7a]=false;keys[0x20]=true;check(runtime.tick(frame,keys).speed==5,"setup speed wrong");
        {std::ofstream file(path);file<<"[Keys]\nToggleMeditation=F8\nAccelerate=G\n";}
        frame.real_seconds=1;keys[0x77]=true;d=runtime.tick(frame,keys);
        check(d.restore_owned_effects && d.speed==1,"rebind did not stop speed");
        runtime.complete({d.operation,true},1);check(runtime.tick(frame,keys).phase==Phase::Idle,"held rebound key activated");
    }});
    tests.push_back({"complete meditation animations still require sword dance first", []{
        auto caps=supported();caps.fade=false;Controller c(caps);auto f=ready();
        f.enter_down=true;f.accelerate_down=true;
        for(auto phase:{Phase::SwordDance,Phase::ReleaseDanceCamera,Phase::SitDown}) {
            auto d=c.tick(f);check(d.phase==phase && d.speed==1 && d.protect_player,"dance or sit-down skipped");
            finish(c);
        }
        check(c.tick(f).phase==Phase::Seated,"sit-down did not enter meditation");
    }});
    tests.push_back({"background playback keeps pose and ignores other-window keys", []{
        Controller c(supported());auto f=ready();enter(c,f);f.accelerate_down=true;c.tick(f);
        const auto operation=c.desired().operation;
        f.focused=false;f.direction_pressed=true;f.direction_down=true;f.enter_down=true;
        f.real_seconds=120;auto d=c.tick(f);
        check(d.phase==Phase::Seated && d.operation==operation && d.loop_seated_pose && d.protect_player,"background cancelled pose");
        check(d.speed==1,"other-window space accelerated game");
        f.direction_down=false;f.direction_pressed=false;f.enter_down=false;c.tick(f);
        f.focused=true;f.direction_down=true;
        check(c.tick(f).phase==Phase::StandUp,"foreground direction no longer exits");
    }});
    tests.push_back({"dance and sitting transitions can complete in background", []{
        Controller c(supported());auto f=ready();f.enter_down=true;c.tick(f);f.enter_down=false;f.focused=false;
        for(auto phase:{Phase::SwordDance,Phase::ReleaseDanceCamera,Phase::SitDown}){
            check(c.tick(f).phase==phase,"background cancelled transition");finish(c);
        }
        check(c.tick(f).phase==Phase::Seated,"background transition did not reach seated");
    }});
    tests.push_back({"seated loop survives elapsed time, clip completions and acceleration", []{
        Controller c(supported());auto f=ready();enter(c,f);
        const auto operation=c.desired().operation;
        for(int i=1;i<=8;i++) {
            f.real_seconds=i*600.0;f.accelerate_down=(i%2==1);
            auto d=c.tick(f);
            check(d.phase==Phase::Seated && d.loop_seated_pose && d.operation==operation,"loop restarted or timed out");
            check(d.speed==(f.accelerate_down?5.0:1.0) && d.lock_actions,"space changed pose or unlocked actions");
            finish(c,f.real_seconds);
            check(c.desired().phase==Phase::Seated && c.desired().operation==operation,"clip end exited meditation");
        }
    }});
    tests.push_back({"entry key cannot exit meditation; fresh direction press exits once", []{
        Controller c(supported());auto f=ready();enter(c,f);
        f.enter_down=true;check(c.tick(f).phase==Phase::Seated,"entry key still toggles exit");
        f.enter_down=false;f.direction_down=true;f.accelerate_down=true;
        auto d=c.tick(f);check(d.phase==Phase::StandUp && d.speed==1,"direction did not take priority over boost");
        const auto operation=d.operation;
        check(c.tick(f).operation==operation,"held direction restarted getup");
    }});
    tests.push_back({"direction held before meditation needs a new press", []{
        Controller c(supported());auto f=ready();f.direction_down=true;enter(c,f);
        check(c.tick(f).phase==Phase::Seated,"old movement input caused immediate exit");
        f.direction_down=false;c.tick(f);f.direction_down=true;
        check(c.tick(f).phase==Phase::StandUp,"fresh movement input was ignored");
    }});
    tests.push_back({"all configured direction keys exit through runtime", [&]{
        const auto path=output/"directions.ini";{std::ofstream file(path);file<<defaults;}
        for(auto direction:Keys{}.exit_directions) {
            Runtime runtime(path,supported());auto f=ready();std::array<bool,256> keys{};
            keys[0x7a]=true;auto d=runtime.tick(f,keys);runtime.complete({d.operation,true},0);
            keys[0x7a]=false;d=runtime.tick(f,keys);runtime.complete({d.operation,true},0);
            d=runtime.tick(f,keys);runtime.complete({d.operation,true},0);
            keys[0x20]=true;d=runtime.tick(f,keys);check(d.loop_seated_pose && d.speed==5,"space did not preserve loop");
            keys[direction]=true;d=runtime.tick(f,keys);
            check(d.phase==Phase::StandUp && d.speed==1 && d.lock_actions,"movement bypassed protected getup");
        }
    }});
    tests.push_back({"direction rebinding is parsed and conflicting keys are rejected", []{
        const auto prefix=std::string("[Keys]\nEnterMeditation=F11\nAccelerate=Space\n");
        auto keys=parse_config(prefix+"ExitDirections=I,J,K,L\n");
        check(keys.exit_directions==std::vector<unsigned>{'I','J','K','L'},"custom movement keys ignored");
        for(auto value:{"", "W,", "W,,A", "W,W", "Space", "F11"}) {
            bool rejected=false;try{parse_config(prefix+"ExitDirections="+value);}catch(const std::exception&){rejected=true;}
            check(rejected,"invalid exit directions accepted");
        }
        check(parse_config("[Keys]\nToggleMeditation=F11\nAccelerate=Space\n")==Keys{},"legacy entry alias broke");
    }});
    tests.push_back({"new direction exits even while an older direction remains held", [&]{
        const auto path=output/"direction-chord.ini";{std::ofstream file(path);file<<defaults;}
        Runtime runtime(path,supported());auto f=ready();std::array<bool,256> keys{};
        keys['W']=true;keys[0x7a]=true;
        auto d=runtime.tick(f,keys);runtime.complete({d.operation,true},0);
        keys[0x7a]=false;d=runtime.tick(f,keys);runtime.complete({d.operation,true},0);
        d=runtime.tick(f,keys);runtime.complete({d.operation,true},0);
        check(runtime.tick(f,keys).phase==Phase::Seated,"old held direction exited");
        keys['A']=true;
        check(runtime.tick(f,keys).phase==Phase::StandUp,"new direction in chord ignored");
    }});
    tests.push_back({"dance camera must release before free pose following starts", []{
        Controller c(supported()); auto f=ready(); f.enter_down=true;
        auto d=c.tick(f); const auto dance=d.operation;
        check(d.camera==CameraIntent::PairedDance && d.dance_variant>=0 && d.dance_variant<5,"paired dance not selected");
        finish(c); d=c.desired();
        check(d.phase==Phase::ReleaseDanceCamera && d.camera==CameraIntent::ReleaseDance,"camera release skipped");
        c.complete({dance,true},0);
        check(c.desired().phase==Phase::ReleaseDanceCamera,"body completion released camera");
        finish(c); check(c.desired().phase==Phase::SitDown && c.desired().camera==CameraIntent::FreePoseFollow,"free camera not selected before sitting");
        finish(c); check(c.desired().loop_seated_pose && c.desired().camera==CameraIntent::FreePoseFollow,"seated camera locked");
        f.direction_down=true; d=c.tick(f);
        check(d.phase==Phase::StandUp && d.camera==CameraIntent::FreePoseFollow,"rising camera not free");
        finish(c); check(c.desired().camera==CameraIntent::RestoreOwned,"owned height not released");
    }});
    tests.push_back({"camera release failure or timeout cannot proceed to sitting", []{
        for(bool timeout:{false,true}) {
            Controller c(supported()); auto f=ready(); f.enter_down=true; c.tick(f); finish(c);
            if(timeout) { f.real_seconds=3.1; c.tick(f); }
            else c.complete({c.desired().operation,false},0);
            check(c.desired().phase==Phase::Restore && c.desired().camera==CameraIntent::RestoreOwned,"camera still owned while sitting");
        }
    }});
    tests.push_back({"one ready dance-camera pair is selected once per entry", []{
        auto caps=supported(); caps.ready_dance_pairs=(1u<<1)|(1u<<4);
        Controller c(caps,123); auto f=ready(); unsigned seen=0;
        for(int entry=0;entry<100;++entry) {
            f.enter_down=false;c.tick(f); f.enter_down=true; auto d=c.tick(f);
            check(d.dance_variant==1 || d.dance_variant==4,"unavailable dance chosen");
            const auto variant=d.dance_variant; seen |= 1u<<variant;
            for(int frame=0;frame<20;++frame) check(c.tick(f).dance_variant==variant,"pair reshuffled during playback");
            finish(c); check(c.desired().dance_variant==variant,"release lost selected camera");
            finish(c);finish(c);c.cancel(0);finish(c);
        }
        check(seen==caps.ready_dance_pairs,"available variants not reached");
    }});
    int failures=0;
    for(auto& test:tests){try{test.second();std::cout<<"PASS "<<test.first<<'\n';}
        catch(const std::exception& e){++failures;std::cerr<<"FAIL "<<test.first<<": "<<e.what()<<'\n';}}
    std::cout<<tests.size()-failures<<'/'<<tests.size()<<" passed (offline controller only; no game integration)\n";
    return failures ? 1 : 0;
}
