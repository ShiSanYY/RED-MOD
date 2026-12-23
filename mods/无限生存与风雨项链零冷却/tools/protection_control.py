import trial_control as control
control.OUT=control.ROOT/'build/protection-trial-v1'
control.DLL=control.OUT/'ProtectionTrial.dll'
control.ENTRY_RVA=0x1703745
control.HOOK_TEST=control.OUT/'hook-tests-result.txt'
control.loader.TRIAL=control.OUT;control.loader.DLL=control.DLL
control.ALLOWED={'StartResourceTrial','StopResourceTrial','ResourceTrialState','ResourceTrialChanges','NecklaceChanges','DeathBlocks','BreathChanges','TrialRemainingMilliseconds'}
if __name__=='__main__':control.main()
