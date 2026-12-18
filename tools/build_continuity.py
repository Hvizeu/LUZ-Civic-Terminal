"""Build LUZ's bundled Windows IL2CPP bridge without game assemblies or game execution."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LOADER_URL = 'https://builds.bepinex.dev/projects/bepinex_be/788/BepInEx-Unity.IL2CPP-win-x64-6.0.0-be.788%2B5b766a3.zip'
LOADER_HASH = '46CF1EF802BDF8CB6587FC1E4D98F7AF1073A60487B39A64E230E6F6E4C23AEC'
# Runtime identities only. be.788 stays the compiler input; the payload binds to be.793 unchanged.
LOADERS = {'be788': LOADER_HASH, 'be793': 'BD556379B6AD83F5FDC57B768776C1138BAD45EEF491D18F832806D5F1FFECAE'}

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest().upper()

def catalog():
    def rule(owner, name, implementation='native', dependencies=()):
        return dict(Owner=owner, Name=name, Implementation=implementation, Dependencies=list(dependencies))
    save = ('core/save-lifecycle',)
    rules = [rule('core', 'save-lifecycle'), rule('core', 'input-display', 'unbound-input-v1'),
             rule('bettertime', 'module', dependencies=save), rule('bettertime', 'clock', dependencies=save),
             rule('unofficialpatch', 'module', dependencies=save), rule('unofficialpatch', 'inventory-transactions', dependencies=save),
             rule('expanded', 'module', dependencies=('core/save-lifecycle', 'unofficialpatch/module', 'unofficialpatch/inventory-transactions')),
             rule('citylife', 'module', dependencies=save), rule('framework', 'module', dependencies=save),
             rule('framework', 'catalogue', dependencies=save), rule('framework', 'behaviours', dependencies=('framework/catalogue',)),
             rule('furniturelab', 'module', dependencies=save)]
    identities = [
        ('25984046-be788', 'C65362434D61434A6FF5BFF771E7C2C44F2AEEABFDB1398C10B25FD9CBCF424E',
         '012A276B3D48E5CD85E0AD910B427742C0052FA9F974BFFDCEA30A30A4915FC5'),
        ('26118043-be788', '8A1265FF519B6D876E5403684CA9581FB18825FA6F818DCA1C5346AD8C147E46',
         'C894031A903839ED1A382D8496EF2C746C196C9FF8CFB9823050C1D97BB1033E'),
        ('26295359-be788', '86545EF32D8D28969E166FA4DCF8DAD7922315ED8F1913A22D8635848633639A',
         '5581C98E405E7FA01DA89A392F38D9C8701F2776B7413325ED350490DDBC1DB6'),
        ('26480394-be788', '5C6760DD4BAFDBD423D7B6BFE6535908F2FB8172B50FA7C88F591092721BC9DE',
         '826B55EF711489189A40C90AF71342343DE8B3978E3A2E9391DD7AC2F3797FBF'),
        ('26631852-be788', 'F343F858818857FDCCD3EA139BD22C0204724336E3F471F0BFD65C4013593A15',
         'CEA0E7D9AE9792616D0016EE817A34C8FCB3D246A4CE6661B0A2B54AC486438A'),
        ('26799517-be788', 'F040E96D6511D880D1EBF5BF45E317E7F9BBA5BF0BCCE42435A3A64599ED7695',
         'E6BFEDD00DD964B89B26DDB829EE655A95D0AB160E27F891BC979E44559C66F1'),
        ('27102718-be788', 'A1961E9AA888976892AE0B23C0BCC5DE266C1E5E94F523EC333077A6191E8156',
         'E0127CB5DEF25CB0F4BC205FC7BB3D87D16D7639B78D7B66184A5BE5AAC26663'),
        ('27285797-be788', '01BF1B7DFE97052EA9B5DF7456380D2061FF6EBE47DD95A9B2CEF28997F50999',
         '4FC5579248BA8FA8D3C3A27B508289F86E6A9B7B399B59340822E40234382BEA'),
        ('27472720-be788', '65833AD2417ECE16DDFCFC134B910502B69486A93C5DB51327911D98163CE305',
         'F893F591E4DF31A910DC9B75C6BF69F438F0E0FFB66D83B54C24D2789C61095E'),
        ('27285797-be793', '01BF1B7DFE97052EA9B5DF7456380D2061FF6EBE47DD95A9B2CEF28997F50999',
         '4FC5579248BA8FA8D3C3A27B508289F86E6A9B7B399B59340822E40234382BEA'),
        ('27472720-be793', '65833AD2417ECE16DDFCFC134B910502B69486A93C5DB51327911D98163CE305',
         'F893F591E4DF31A910DC9B75C6BF69F438F0E0FFB66D83B54C24D2789C61095E')]
    return dict(Schema=1, Version='0.2.8', Builds=[dict(Id=build_id, Identity=dict(
        Native=native, Metadata=metadata, Loader=LOADERS[build_id.split('-')[1]]), Capabilities=rules)
        for build_id, native, metadata in identities])

def maintained_support():
    def module(guid, assembly, owner, name, capabilities, companions=()):
        return dict(Guid=guid, Assembly=assembly, Owner=owner, DisplayName=name,
                    Capabilities=list(capabilities), Companions=list(companions))
    def companion(root, pattern, slot, validation='json-revision', minimum=1, maximum=1):
        return dict(Root=root, Pattern=pattern, Slot=slot, Required=False, Validation=validation,
                    SchemaMinimum=minimum, SchemaMaximum=maximum, RevisionProperty='Revision')
    return dict(Schema=1, Modules=[
        module('hvizeu.nivalis.slowdays', 'NivalisSlowDays', 'bettertime', 'Better Time', ['module', 'clock']),
        module('hvizeu.nivalis.unofficialpatch', 'NivalisUnofficialPatch', 'unofficialpatch', 'Nivalis Unofficial Patch', ['module', 'inventory-transactions'], [
            companion('config', 'NivalisUnofficialPatch/Hauling/{slot}.json', 'sha256', minimum=1, maximum=4),
            companion('config', 'NivalisUnofficialPatch/ManagerPolicies/{slot}.json', 'sha256', minimum=2, maximum=5)]),
        module('hvizeu.nivalis.expanded', 'NivalisExpanded', 'expanded', 'Nivalis Expanded', ['module']),
        module('hvizeu.nivalis.citylife', 'NivalisCityLife', 'citylife', 'Nivalis City Life', ['module'], [
            companion('config', 'NivalisCityLife/Saves/{slot}.json', 'sha256-upper', minimum=1, maximum=3)]),
        module('hvizeu.nivalis.furnishings', 'NivalisFurnishings', 'framework', 'Nivalis Object Framework', ['module', 'catalogue', 'behaviours']),
        module('hvizeu.nivalis.furniturelab', 'NivalisFurnitureLab', 'furniturelab', 'Nivalis Furniture Lab', ['module'])])

def build(loader=None):
    with tempfile.TemporaryDirectory(prefix='luz-continuity-build-') as temp:
        temp = Path(temp)
        if loader is None:
            archive = temp / 'loader.zip'
            request = urllib.request.Request(LOADER_URL, headers={'User-Agent': 'LUZ-Civic-Terminal-Build/0.8.4 (+https://github.com/Hvizeu/LUZ-Civic-Terminal)'})
            with urllib.request.urlopen(request, timeout=60) as response, archive.open('wb') as output:
                total = 0
                while block := response.read(1024 * 1024):
                    total += len(block)
                    if total > 128 * 1024 * 1024: raise RuntimeError('Loader download exceeds build-input limit')
                    output.write(block)
            # Only compiler references are extracted. Nothing is installed or distributed.
            loader = temp / 'references'; loader.mkdir()
            with zipfile.ZipFile(archive) as package:
                for name in ('BepInEx.Core.dll', 'BepInEx.Unity.IL2CPP.dll', '0Harmony.dll'):
                    (loader / name).write_bytes(package.read('BepInEx/core/' + name))
        loader = Path(loader).resolve()
        if digest(loader / 'BepInEx.Unity.IL2CPP.dll') != LOADER_HASH: raise RuntimeError('Unrecognized IL2CPP loader compiler input')
        # Subsequent fixture builds must work from this repository alone. Compiler
        # references stay in ignored build storage and are never launcher payloads.
        references = ROOT / 'build/continuity-references'; references.mkdir(parents=True, exist_ok=True)
        for name in ('BepInEx.Core.dll', 'BepInEx.Unity.IL2CPP.dll', '0Harmony.dll'):
            if (loader / name).resolve() != (references / name).resolve(): shutil.copy2(loader / name, references / name)
        subprocess.run(['dotnet', 'build', str(ROOT / 'Continuity/Runtime/Runtime.csproj'), '-c', 'Release',
                        '--nologo', '-v', 'minimal', '-p:UseSharedCompilation=false', '-p:LoaderDirectory=' + str(references)], cwd=ROOT, check=True, env={**os.environ, 'MSBUILDDISABLENODEREUSE': '1', 'DOTNET_CLI_USE_MSBUILD_SERVER': '0'})
        output = ROOT / 'Continuity/Payload'; output.mkdir(parents=True, exist_ok=True)
        for name in ('Luz.Continuity.Runtime.dll', 'Luz.Continuity.dll'):
            shutil.copy2(ROOT / 'Continuity/Runtime/bin/Release/net6.0' / name, output / name)
        (output / 'catalog.json').write_text(json.dumps(catalog(), indent=2) + '\n', encoding='utf8')
        (output / 'maintained-support.json').write_text(json.dumps(maintained_support(), indent=2) + '\n', encoding='utf8')
        (output / 'payload.json').write_text(json.dumps({name: digest(output / name) for name in
            ('Luz.Continuity.Runtime.dll', 'Luz.Continuity.dll', 'catalog.json', 'maintained-support.json')}, indent=2) + '\n', encoding='utf8')
        print('Verified continuity runtime, API and build catalog:', output)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--loader', type=Path)
    build(parser.parse_args().loader)
