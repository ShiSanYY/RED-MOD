"""Refresh active Mod status from the verified 2976 trial package record."""

from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[2]
PACKAGES = json.loads((ROOT / 'research/update-2976/TEST-PACKAGES.json').read_text('utf-8'))['packages']
BEGIN = '<!-- UPDATE-2976-TEST -->'
END = '<!-- /UPDATE-2976-TEST -->'


def main():
    for item in PACKAGES:
        path = ROOT / 'mods' / item['mod'] / 'README.md'
        text = path.read_text('utf-8-sig')
        package = '../../' + item['package']
        scope = ('本轮保留 F10 无篝火、F11 有篝火及最后保存的武器位置。'
                 if item['mod'] == '冥想功能' else '本轮保留用户最后确认的功能范围与配置。')
        note = (f'{BEGIN}\n'
                f'## 2976 联合测试包：{item["version"]}（游戏内待验收）\n\n'
                f'已生成并校验 [{item["name"]} {item["version"]} 测试 ZIP]({package})'
                f'及同名 `.zip.sha256`。本包适配游戏 `1.0.0.2976`，仅在项目目录；'
                '离线检查与只读预检通过，实际 DMM 加载、画面和组合效果尚未验收。'
                '统一安装包目录内仅保留当前 2976 包；测试时请在 DMM 停用同功能旧版，'
                '不要同时启用已退役的劲法或冰冻特效包。正式交付仍需新版游戏效果验收。\n\n'
                f'{scope}已退役的两款 Mod 不参与本轮更新。候选以本节及'
                '[2976 统一验收清单](../../research/update-2976/2976联合验收清单.md)为准；'
                '下文的旧版本说明保留作历史记录。\n'
                f'{END}\n\n')
        if BEGIN in text:
            start = text.index(BEGIN)
            finish = text.index(END, start) + len(END)
            text = text[:start] + note.rstrip() + text[finish:]
        else:
            text = note + text
        if item['mod'] == '比吉奥内模型替换':
            text = text.replace('更新后的 48 处跨 Mod 钩子范围检查无交叠',
                                '更新后的 50 处跨 Mod 钩子范围检查无交叠')
        path.write_text(text, encoding='utf-8')
    gear = ROOT / 'mods/存档装备齿轮添加/README.md'
    text = gear.read_text('utf-8-sig')
    notice = ('<!-- UPDATE-2976 -->\n'
              '**2976 状态：暂不支持。** 这是一次性装备内存工具，不是常驻 ASI，'
              '当前只验证过游戏 2944。不要为 2976 删除旧哈希门禁或运行 `apply`；'
              '本轮没有新的齿轮添加请求，也未对当前游戏进程写入装备。'
              '如以后需要再次添加，先重新确认目标装备、当前版本结构与存档备份。\n'
              '<!-- /UPDATE-2976 -->\n\n')
    if '<!-- UPDATE-2976 -->' not in text:
        text = notice + text
    gear.write_text(text, encoding='utf-8')
    print('updated', len(PACKAGES), 'active Mod READMEs and gear-tool status')


if __name__ == '__main__':
    main()
