import evaluated_control as profile
control=profile.control
control.OUT=control.ROOT/'build/resource-evaluated-v2'
control.DLL=control.OUT/'ResourceEvaluatedV2.dll'
control.HOOK_TEST=control.OUT/'hook-tests-result.txt'
control.loader.TRIAL=control.OUT;control.loader.DLL=control.DLL
if __name__=='__main__':control.main()
