"""Create the isolated no-lantern equipment candidate from accepted 2850 source.

Does not change the accepted runtime, build entry or distributed package.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = ROOT / 'src/game-2850'
    dest = ROOT / 'src/campfire-2850'
    dest.mkdir(parents=True, exist_ok=True)
    for name in ('meditation_equipment.hpp', 'meditation_equipment_session.hpp'):
        target = dest / name
        if target.exists():
            raise ValueError('Candidate exists; edit it directly, never regenerate over work')
        text = (source / name).read_text(encoding='utf8')
        text = re.sub(r'\b7\b', '5', text)
        if name == 'meditation_equipment.hpp':
            text = text.replace(',"CD_Lantern","CD_Lantern_Ring"', '')
            text = text.replace('{0u,2u,5u,6u}', '{0u,2u}')
            begin = text.index('        // User requested the midpoint')
            end = text.index('        t.position=', begin)
            text = text[:begin] + '''        const float length=bounds[5]-bounds[2];if(length<.05f)return false;
        const float tilt=i==0?.2094395102f:-.1745329252f;
        t.rotation=multiply(yaw,multiply({0,0,std::sin(-tilt/2),std::cos(-tilt/2)},upright));
        anchor[2]=bounds[2]+length*.2f;
        const float x=i==0?.46f:.72f,z=.48f+(i==0?-.5f:.5f)*depth_gap;
        anchor=rotate(t.rotation,anchor);const float y=feet[1]-anchor[1];
''' + text[end:]
        else:
            text = text.replace('return i==0||i==2||i==5||i==6;', 'return i==0||i==2;')
        target.write_text(text, encoding='utf8')
    test = (ROOT / 'tests/game-2850/meditation_equipment_session_tests.cpp').read_text(encoding='utf8')
    test = re.sub(r'\b7\b', '5', test)
    test = test.replace('true,true,true,true,true,true,true', 'true,true,true,true,true')
    test = test.replace('1,1,1,1,1,1,1', '1,1,1,1,1')
    test = test.replace('world_count==4', 'world_count==2').replace('local_count==4', 'local_count==2')
    test = test.replace('freeze_count==8', 'freeze_count==4').replace('local_count==3', 'local_count==1')
    test = test.replace('failing.writes[5]==0', 'failing.writes[3]==0')
    test = test.replace('&&alpha_failure.opacity_writes[5]==0&&alpha_failure.opacity_writes[6]==0', '')
    test = test.replace('ground swords and lamp never faded', 'ground swords never faded; no lantern models managed')
    target = ROOT / 'tests/campfire-2850/meditation_equipment_session_tests.cpp'
    if target.exists():
        raise ValueError('Candidate test exists')
    target.write_text(test, encoding='utf8')


if __name__ == '__main__':
    main()
