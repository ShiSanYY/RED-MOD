"""Prepared candidate. Start only after the user's explicit ready reply."""
import trial_control as control
control.OUT=control.ROOT/'build/resource-evaluated-v1'
control.DLL=control.OUT/'ResourceEvaluated.dll'
control.ENTRY_RVA=0xc4e6a8b
control.HOOK_TEST=control.OUT/'hook-tests-result.txt'
control.loader.TRIAL=control.OUT;control.loader.DLL=control.DLL
control.ALLOWED=(*control.ALLOWED,'HookCalls','OwnedCalls','EvaluatedChanges','TrialRemainingMilliseconds')
if __name__=='__main__':control.main()
