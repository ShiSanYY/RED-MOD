// Separate translation unit: retain the reviewed implementation without
// colliding with the protection module's private state or public exports.
#define StartMod SurvivalStartResources
#define StopMod SurvivalStopResources
#define ModState SurvivalResourcesState
#define ModChanges SurvivalResourcesChanges
#define ModActive SurvivalResourcesActive
#define EnabledFlags SurvivalResourcesFlags
#define LegacyRemainingMilliseconds SurvivalResourcesLegacyRemaining
#define DllMain SurvivalResourcesAttach
#include "resource_runtime.cpp"
