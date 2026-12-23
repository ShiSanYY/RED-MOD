import trial_control as control
control.OUT=control.ROOT/'build/resource-dual-v1'
control.DLL=control.OUT/'ResourceDual.dll'
control.ENTRY_RVA=0x171e630
control.HOOK_TEST=control.OUT/'hook-tests-result.txt'
control.loader.TRIAL=control.OUT;control.loader.DLL=control.DLL
control.ALLOWED=(*control.ALLOWED,'HookCalls','OwnedCalls')
if __name__=='__main__':control.main()
