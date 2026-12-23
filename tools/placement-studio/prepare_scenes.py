"""Bake verified rigid/skin geometry and observed placement into project previews."""
from export_models import *
def rotation(q):
    x,y,z,w=q
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
      [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
      [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def matrix(t):
    m=np.eye(4);m[:3,:3]=rotation(t[3:7])@np.diag(t[:3]);m[:3,3]=t[7:10]
    if len(t)==12:m[0,3]+=t[10]*1000;m[2,3]+=t[11]*1000
    return m
def prepare(modname):
    mod=ROOT/'mods'/modname;out=mod/'preview-calibrated';assets=out/'assets'
    snap=json.loads((assets/'capture.json').read_text('utf8'));meta=json.loads((assets/'models.json').read_text('utf8'))
    mounted=snap['mode']=='mounted';root=snap['horse_root' if mounted else 'player_root'];origin=matrix(root['local']);inv=np.linalg.inv(origin)
    config={'mode':snap['mode'],'pid':snap['pid'],'utc':snap['utc'],'models':[],'omitted':[],
      'baseVersion':'0.2.13' if mounted else '1.7.13','capture_sha256':hashlib.sha256((assets/'capture.json').read_bytes()).hexdigest()}
    names=['CD_TwoHandWeapon_Sword','CD_TwoHandWeapon_Sword_IN'] if mounted else ['CD_MainWeapon_Sword_R','CD_TwoHandWeapon_Sword']
    for a in snap['equipment']['attachments']:
        if a['name'] not in names:continue
        assert a['scene']['inherit']==[0,0,0],a['name']
        c=a['model_component'];m=meta[c['model']]
        sockets=json.loads((ROOT/'tools/placement-studio/sockets.json').read_text('utf8'))
        socket=next(s for s in sockets if s['mod']==modname and s['name']==a['name'] and s['key']==a['scene']['socket_keys'][1])
        assert np.max(np.abs(matrix(socket['cached'])-matrix(socket['descriptor_transform'])))<1e-6
        # GetWorld(2619c00) applies the inverse child socket even when all
        # inheritance flags are disabled. Stored local is NOT the mesh pose.
        pose=inv@matrix(a['scene']['local'])@np.linalg.inv(matrix(socket['cached']))@matrix(c['local'])
        later=next(x for x in snap['equipment_after']['attachments'] if x['name']==a['name'])
        motion=float(np.linalg.norm(matrix(later['scene']['local'])[:3,3]-matrix(a['scene']['local'])[:3,3]))
        assert motion<.01,('capture moved',motion)
        role='secondary' if 'TwoHand' in a['name'] else 'primary'
        if '_IN' in a['name']:role='scabbard'
        config['models'].append({'role':role,'model':c['model'],'geometry':m,'matrix':pose.T.flatten().tolist(),
          'lengthCm':(m['max'][2]-m['min'][2])*100,'captureMotionMeters':motion,'childSocket':socket['cached'],'visible':a['enabled']==1 and a['opacity']>.01})
    if mounted:
        bones=json.loads((mod/'research/placement-studio/source/horse-skeleton.json').read_text('utf8'));byhash={b['hash']:b for b in bones}
        main=snap['horse_scenes'][0]['components'][0]['bones']
        for node in snap['horse_scenes']:
          for c in node['components']:
            path=c.get('model')
            if not path or not c['enabled'] or c['opacity']<=.01:continue
            m=meta[path];data=decompress_type1_pac((mod/'research/placement-studio/source'/Path(path).name).read_bytes(),0)
            parser=PacParser();h=parser._parse_header(data);s=next(s for s in h['sections'] if s['index']==0);region=data[s['offset']:s['offset']+s['size']];tables=[]
            for at in range(len(region)-6):
                n=struct.unpack_from('<H',region,at)[0]
                if not 1<=n<=160 or at+2+n*4>len(region):continue
                keys=struct.unpack_from('<'+str(n)+'I',region,at+2)
                if len(set(keys))==n and all(k in byhash for k in keys):tables.append([byhash[k] for k in keys])
            if len(tables)!=1:config['omitted'].append({'model':path,'reason':'unverified bone table'});continue
            table=tables[0];blob=(assets/m['file']).read_bytes();baked=bytearray();parts=[];allpos=[];failure=None
            palette=c.get('bones',main)
            skin=[];missing=set()
            for bone in table:
                if bone['name'] not in palette:
                    missing.add(len(skin));skin.append(np.eye(4));continue
                live=np.array(palette[bone['name']]['matrix']).reshape(4,4)
                inverse=np.array(bone['inverseBind']).reshape(4,4)
                skin.append(inverse@live)
            if failure:config['omitted'].append({'model':path,'reason':failure});continue
            skin=np.array(skin)
            for part in m['parts']:
                n=part['vertices'];pos=np.frombuffer(blob,dtype='<f4',count=n*3,offset=part['offset']).reshape(n,3)
                idx=np.frombuffer(blob,dtype='<u4',count=part['indices'],offset=part['offset']+n*24)
                ids=np.frombuffer(blob,dtype='<u2',count=n*8,offset=part['skinOffset']).reshape(n,8)
                weights=np.frombuffer(blob,dtype='<f4',count=n*8,offset=part['skinOffset']+n*16).reshape(n,8)
                referenced,remapped=np.unique(idx,return_inverse=True)
                pos=pos[referenced];ids=ids[referenced];weights=weights[referenced];idx=remapped.astype('<u4');n=len(pos)
                used=set(ids[weights>0].tolist())
                if max(used)>=len(skin) or used&missing:
                    print('UNRESOLVED',Path(path).name,part['name'],'max',max(used),'palette',len(skin),'missing',[table[i]['name'] for i in sorted(used&missing)])
                    config['omitted'].append({'model':path,'part':part['name'],'reason':'cloth or facial bones not captured'});continue
                homogeneous=np.column_stack((pos,np.ones(n)));result=np.zeros((n,4))
                for i in range(8):
                    active=weights[:,i]>0
                    result[active]+=np.einsum('ni,nij->nj',homogeneous[active],skin[ids[active,i]])*weights[active,i,None]
                assert np.max(np.abs(result[:,3]-1))<.001
                points=result[:,:3].astype('<f4');assert np.isfinite(points).all() and np.max(np.abs(points))<10
                parts.append({'name':part['name'],'vertices':n,'indices':len(idx),'offset':len(baked)})
                for array in (points,np.zeros_like(points),idx):baked.extend(array.tobytes())
                allpos.append(points)
            if failure:config['omitted'].append({'model':path,'reason':failure});continue
            if not allpos:continue
            filename='posed-'+m['file'];(assets/filename).write_bytes(baked);points=np.concatenate(allpos)
            geom={'file':filename,'parts':parts,'min':points.min(0).tolist(),'max':points.max(0).tolist()}
            config['models'].append({'role':'horse','model':path,'geometry':geom,'matrix':matrix(c['local']).T.flatten().tolist(),'visible':True})
        print('Skin omissions',config['omitted'])
        assert any('/body/body/' in m['model'] for m in config['models'])
        config['horseSettings']=[.173,.017,1.734,10,-14.4,6.4]
    (out/'scene.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf8')
    print(modname,'models',len(config['models']),'omitted',config['omitted'])
    return config
if __name__=='__main__':
    for name in ('马上武器安放','冥想功能'):prepare(name)
