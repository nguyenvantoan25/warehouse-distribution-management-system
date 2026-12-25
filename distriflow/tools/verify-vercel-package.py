"""Read-only validation of a share archive; never opens local credentials or databases."""
import argparse
import hashlib
import json
from pathlib import PurePosixPath
from zipfile import ZipFile


def verify(path):
    prefix = 'DistriFlow-Vercel/'
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate archive paths')
        for name in names:
            parts = PurePosixPath(name).parts
            if not name.startswith(prefix) or '..' in parts or '\\' in name:
                raise ValueError('Unsafe archive path')
            relative = name[len(prefix):]
            leaf = parts[-1].lower()
            if (leaf.startswith('.env') and leaf not in {'.env.example','.env.vercel.example'}
                    or leaf == 'accounts.local.json'
                    or any(part.lower() in {'node_modules','.git','.vercel','.tools','.runtime','backups','__pycache__','tests'} for part in parts)
                    or leaf.endswith(('.dump','.db','.sqlite','.sqlite3','.log','.pem','.key','.apk','.aab','.pyc'))):
                raise ValueError('Private or generated file included: '+relative)
        manifest = archive.read(prefix+'MANIFEST.sha256').decode('utf-8').splitlines()
        recorded = set()
        for line in manifest:
            expected, relative = line.split('  ',1)
            if relative in recorded or hashlib.sha256(archive.read(prefix+relative)).hexdigest() != expected:
                raise ValueError('Manifest hash mismatch or duplicate')
            recorded.add(relative)
        if recorded != {name[len(prefix):] for name in names if name != prefix+'MANIFEST.sha256'}:
            raise ValueError('Manifest is incomplete')
        config=json.loads(archive.read(prefix+'vercel.json'))
        assert config['services']['api']['entrypoint']=='vercel_app:app'
        assert config['rewrites'][0]['destination']=={'service':'api'}
        assert config['rewrites'][-1]['destination']=={'service':'web'}
        for required in ['backend/vercel_app.py','backend/app/core/cloud_environment.py','backend/app/setup/cloud_bootstrap.py','backend/migrations/versions/20261213_16_account_avatar.py','frontend/pnpm-lock.yaml','frontend/src/app/access.ts','README.md']:
            assert required in recorded, 'Required source missing: '+required
        return {'files':len(names),'manifest':'verified','privateFiles':'excluded','routing':'api-before-spa'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    print(json.dumps(verify(parser.parse_args().archive)))
