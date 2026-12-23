import trial_control as control
control.OUT=control.ROOT/'build/resource-trace-v1'
control.DLL=control.OUT/'ResourceTrace.dll'
control.ENTRY_RVA=0x17181bb
control.loader.TRIAL=control.OUT;control.loader.DLL=control.DLL
if __name__=='__main__':control.main()
