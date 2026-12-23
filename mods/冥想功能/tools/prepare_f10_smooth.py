from pathlib import Path
M=Path(__file__).resolve().parents[1];S=M/'src/f10-smooth-1.6.3'
p=S/'sequence_immediate_sit.inl';s=p.read_text('utf8');a=s.index('// F10 uses the already verified');b=s.index('void sit_prepare(){',a);s=s[:a]+s[b:];p.write_text(s,encoding='utf8')
p=M/'tools/build_f10_transition.py';s=p.read_text('utf8').replace('f10-transition-1.6.2','f10-smooth-1.6.3').replace("'version':'1.6.2'","'version':'1.6.3'")
s=s.replace("run([sys.executable,MOD/'tools/test_direct_native_wiring.py',SRC,OUT,ZIG],OUT,'direct_native_wiring');checks.append({'name':'direct_native_wiring','passed':True})","test('smooth_window',[MOD/'tests/f10-transition/smooth_window_tests.cpp'])")
(M/'tools/build_f10_smooth.py').write_text(s,encoding='utf8')
p=M/'tools/package_f10_transition.py';s=p.read_text('utf8').replace('1.6.2','1.6.3').replace('f10-transition-1.6.3','f10-smooth-1.6.3').replace("'MingXiang','1.6.1'","'MingXiang','1.6.2'")
a=s.index("s=s.replace('F10直接坐下");b=s.index('\np.write_text',a)
s=s[:a]+'''s=s.replace('F10改用原版直接盘坐入口，取消手动坐下片段到盘坐的二次切换；', 'F10恢复完整坐下动作，上下半身到末帧时接续原版盘坐；')'''+s[b:]
(M/'tools/package_f10_smooth.py').write_text(s,encoding='utf8')
