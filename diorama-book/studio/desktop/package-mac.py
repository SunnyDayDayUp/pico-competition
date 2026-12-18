"""Create a project-local macOS app with the installed Electron runtime."""
import json,plistlib,subprocess,sys,tempfile,shutil
from pathlib import Path
studio=Path(__file__).resolve().parents[1]
run=studio/'node_modules/electron/dist/Electron.app'
out=studio/'dist'
out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=out) as tmp:
    dest=Path(tmp)/'入卷.app'
    subprocess.run(['ditto',str(run),str(dest)],check=True)
    plist=dest/'Contents/Info.plist'
    info=plistlib.loads(plist.read_bytes())
    info.update(CFBundleIdentifier='local.rujuan.workbench',CFBundleDisplayName='入卷',CFBundleName='入卷')
    plist.write_bytes(plistlib.dumps(info))
    resources=dest/'Contents/Resources'
    (resources/'default_app.asar').unlink(missing_ok=True)
    bootstrap=resources/'app'
    bootstrap.mkdir()
    (bootstrap/'package.json').write_text(json.dumps(dict(name='rujuan-studio',productName='入卷',version='0.1.0',main='main.cjs')))
    (bootstrap/'main.cjs').write_text("require(require('node:path').resolve(process.resourcesPath,'../../../../desktop/main.cjs'));\n")
    # Sign the project-local copy of the runtime, including nested helpers.
    subprocess.run(['codesign','--force','--deep','--sign','-',str(dest)],check=True)
    subprocess.run(['codesign','--verify','--deep','--strict',str(dest)],check=True)
    final=out/dest.name
    if final.exists():
        if not (final/'Contents/Resources/app/main.cjs').is_file():sys.exit('目标目录已有其他应用')
        shutil.move(str(final),str(Path(tmp)/'previous.app'))
    dest.rename(final)
    print(final)
