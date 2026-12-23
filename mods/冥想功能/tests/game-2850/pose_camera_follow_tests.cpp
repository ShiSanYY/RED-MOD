#include "pose_camera_follow.hpp"
#include <iostream>
#include <stdexcept>
using namespace meditation;
void check(bool ok) { if(!ok) throw std::runtime_error("pose-camera expectation failed"); }
bool close(double a,double b) { return std::abs(a-b)<1e-9; }
int main() {
    try {
        PoseCameraSample standing{1,2,true,{3,0,4},{3,1.6,4},{3,1.8,4},{0,1,0}};
        PoseCameraFollow camera;
        check(camera.capture_standing(standing,2));
        auto s=standing;
        // Animation lowers the body while the normal camera remains high.
        for(double h:{1.6,1.4,1.0,.7}) {
            s.pose_anchor.y=h; auto offset=camera.translation(s);
            check(offset && close(offset->y,h-1.6) && offset->x==0 && offset->z==0);
        }
        // Breathing/loop duration and repeated frames cannot accumulate offsets.
        for(int i=0;i<2000;++i) check(close(camera.translation(s)->y,-.9));
        // If the engine already follows the seated body, add nothing.
        s.native_follow_pivot.y=.9; check(close(camera.translation(s)->y,0));
        // A changed native terrain/root position does not alter relative height.
        s.root.y=10; s.pose_anchor.y=10.7; s.native_follow_pivot.y=10.9;
        check(close(camera.translation(s)->y,0));
        // Standing up returns the owned offset to zero, without camera rotation.
        s=standing; check(close(camera.translation(s)->y,0));
        s.actor=3; check(!camera.translation(s)); s=standing; s.world=3; check(!camera.translation(s));
        s=standing; s.verified=false; check(!camera.translation(s));
        s=standing; s.pose_anchor.y=-100; check(!camera.translation(s));
        s=standing; s.world_up={0,0,1}; check(!camera.translation(s));
        // No Y-up assumption: the adapter can verify a Z-up coordinate system.
        s={4,5,true,{0,0,0},{0,0,160},{0,0,180},{0,0,1}};
        check(camera.capture_standing(s,200)); s.pose_anchor.z=70;
        auto offset=camera.translation(s); check(offset && offset->x==0 && offset->y==0 && close(offset->z,-90));
        camera.reset(); check(!camera.translation(s));
        std::cout << "Pose-camera behavior passed: sit/follow/rise, no double offset or drift, identity guards, arbitrary verified up axis.\n";
    } catch(const std::exception& e) { std::cerr<<e.what()<<'\n'; return 1; }
}
