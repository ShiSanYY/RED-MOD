#pragma once
#include <cmath>
#include <cstdint>
#include <optional>

namespace meditation {
struct CameraVector { double x=0,y=0,z=0; };
inline CameraVector operator-(CameraVector a, CameraVector b) { return {a.x-b.x,a.y-b.y,a.z-b.z}; }
inline CameraVector operator*(CameraVector a, double f) { return {a.x*f,a.y*f,a.z*f}; }
inline double dot(CameraVector a, CameraVector b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
inline bool finite(CameraVector a) { return std::isfinite(a.x)&&std::isfinite(a.y)&&std::isfinite(a.z); }
struct PoseCameraSample {
    std::uint64_t world=0, actor=0;
    bool verified=false;
    CameraVector root, pose_anchor, native_follow_pivot, world_up;
    // The bridge must supply the current UNMODIFIED free-camera follow pivot.
    // This is not the render eye/look-at point after mouse rotation, and never
    // our previous translated result. No guessed bone, units or world-up axis.
};

// Computes only a Mod-owned translation of the free camera's follow pivot.
// It cannot set yaw, pitch, FOV or take cinematic control. The adapter applies
// this before the native spring arm/collision processing on the camera thread.
class PoseCameraFollow {
public:
    bool capture_standing(const PoseCameraSample& s, double maximum_height_change) {
        reset();
        if(!valid(s) || !std::isfinite(maximum_height_change) || maximum_height_change<=0) return false;
        world_=s.world; actor_=s.actor; up_=s.world_up;
        standing_anchor_height_=dot(s.pose_anchor-s.root,up_);
        standing_pivot_height_=dot(s.native_follow_pivot-s.root,up_);
        limit_=maximum_height_change; captured_=true; return true;
    }
    std::optional<CameraVector> translation(const PoseCameraSample& s) const {
        if(!captured_ || !valid(s) || s.world!=world_ || s.actor!=actor_ || dot(up_,s.world_up)<0.99999)
            return std::nullopt;
        const double drop=dot(s.pose_anchor-s.root,up_)-standing_anchor_height_;
        if(std::abs(drop)>limit_) return std::nullopt;
        const double target=standing_pivot_height_+drop;
        const double base=dot(s.native_follow_pivot-s.root,up_);
        const double correction=target-base;
        if(!std::isfinite(correction) || std::abs(correction)>limit_) return std::nullopt;
        // If the native follow pivot already lowered with the pose, correction
        // is zero. This avoids applying the same height change a second time.
        return up_*correction;
    }
    void reset() { captured_=false; world_=actor_=0; }
private:
    static bool valid(const PoseCameraSample& s) {
        return s.verified && s.world && s.actor && finite(s.root) && finite(s.pose_anchor)
            && finite(s.native_follow_pivot) && finite(s.world_up)
            && std::abs(dot(s.world_up,s.world_up)-1)<0.00001;
    }
    bool captured_=false;
    std::uint64_t world_=0,actor_=0;
    CameraVector up_;
    double standing_anchor_height_=0,standing_pivot_height_=0,limit_=0;
};
} // namespace meditation
