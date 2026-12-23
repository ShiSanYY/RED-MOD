from pathlib import Path
M=Path(__file__).resolve().parents[1]
t=(M/'tools/package_f10_right.py').read_text('utf8').replace('1.7.1','1.7.2').replace('1.7.0','1.7.1').replace('f10-right-1.7.2','f11-layout-1.7.2')
a=t.index(" old='将剑");b=t.index(" spec[6]=",a)
t=t[:a]+''' spec[5]=spec[5].replace('篝火位于前方约0.85米（按用户箭头移近）','篝火位于人物正前方约1.0米（按2026-09-14红框调整）')
 spec[5]+=' F11主副武器按两条箭头分别调整朝向、缩短横向间距并留出前后间隔，保留约12度/10度轻微倾斜及原有插地深度，自然插地；F10沿用已验收效果。'
'''+t[b:]
(M/'tools/package_f11_layout.py').write_text(t,encoding='utf8')
