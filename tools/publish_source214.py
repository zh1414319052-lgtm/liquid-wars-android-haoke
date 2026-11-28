"""液态战争重制版 2.14 正式版：GPL 对应源码安全同步、resources.zip 打包、GitHub Release 发布与远端回读校验。
绝不上传 APK、私钥、凭据或本机缓存；保留公开仓库历史，不强推。
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'build/publish-2.14'
REPO_DIR = WORK / 'public-repo'
DOC = ROOT / 'docs/game/formal-2.14'

REPO = 'zh1414319052-lgtm/liquid-wars-android-haoke'
REPO_URL = f'https://github.com/{REPO}.git'
HOMEPAGE = 'https://www.haoke.org/software/f2a585b84fbf5b85?platform=android'
TAG = 'v2.14'
GH = r'C:\Program Files\GitHub CLI\gh.exe'

SKIP_PARTS = {'.git', '.gradle', '.cxx', '.godot', 'build', '__pycache__', 'default', '.idea', 'node_modules'}
SKIP_EXTS = ('.pyc', '.dpapi', '.jks', '.p12', '.keystore', '.apk', '.hprof', '.blend1', '.lock', '.sqlite3', '.sqlite3-wal', '.sqlite3-shm')
TEXT_EXTS = {'.md', '.txt', '.json', '.py', '.java', '.gd', '.xml', '.properties', '.gradle', '.yml', '.yaml', '.sh', '.cmd', '.cpp', '.h', '.hpp'}

SECRET_PATTERNS = [
    re.compile(rb'hkai_[-A-Za-z0-9_]{30,}'),
    re.compile(rb'ghp_[A-Za-z0-9]{30,}'),
    re.compile(rb'github_pat_[A-Za-z0-9_]{40,}'),
    re.compile(rb'sk-(?:proj-)?[A-Za-z0-9_-]{32,}'),
    re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----\s*\r?\n[A-Za-z0-9+/=]{40,}'),
]


def sha256_file(p: Path) -> str:
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def is_valid_source(p: Path) -> bool:
    if not p.is_file():
        return False
    rel = p.relative_to(ROOT)
    if any(part in SKIP_PARTS for part in rel.parts):
        return False
    if p.name == 'local.properties' or p.name.endswith(SKIP_EXTS):
        return False
    return True


def scan_no_secrets(p: Path):
    if p.suffix.lower() in TEXT_EXTS and p.stat().st_size < 4_000_000:
        b = p.read_bytes()
        for pat in SECRET_PATTERNS:
            if pat.search(b):
                raise RuntimeError(f'Secret pattern matched in {p}!')


def get_gh_env():
    auth = subprocess.run(
        ['git', 'credential', 'fill'],
        input='protocol=https\nhost=github.com\n\n',
        capture_output=True, text=True, timeout=25,
        env={**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GCM_INTERACTIVE': 'Never'},
    )
    assert auth.returncode == 0, f'git credential fill failed: {auth.stderr}'
    kv = dict(line.split('=', 1) for line in auth.stdout.splitlines() if '=' in line)
    assert kv.get('password'), 'GitHub credential missing'
    return {**os.environ, 'GH_TOKEN': kv['password'], 'GIT_TERMINAL_PROMPT': '0', 'GCM_INTERACTIVE': 'Never'}


def collect_files():
    all_files = set()
    for base in ['app', 'art', 'gradle', 'third_party', 'tools']:
        if (ROOT / base).exists():
            all_files.update(p for p in (ROOT / base).rglob('*') if is_valid_source(p))
    for name in ['.gitignore', 'LICENSE', 'README.md', 'BUILDING.md', 'THIRD_PARTY.md', 'CHANGELOG.md',
                 'build.gradle', 'settings.gradle', 'gradle.properties', 'gradlew', 'gradlew.bat', 'project.properties']:
        if (ROOT / name).is_file():
            all_files.add(ROOT / name)
    for p in (ROOT / 'docs').rglob('*'):
        if is_valid_source(p) and (p.suffix == '.md' or p.name == 'signing-public.json'):
            all_files.add(p)
    for name in ['package.json', 'RELEASE.md', 'update-verification.json']:
        if (DOC / name).is_file():
            all_files.add(DOC / name)

    public = []
    art = []
    for p in sorted(all_files):
        rel = p.relative_to(ROOT).as_posix()
        scan_no_secrets(p)
        if rel.startswith('art/'):
            # 停用的用户音轨 audio-2.07 不随公开资源包分发，与 2.13 保持一致
            if not rel.startswith('art/source/audio-2.07/') and rel != 'art/ASSETS.csv':
                art.append((p, rel))
            if rel == 'art/ASSETS.csv':
                public.append((p, rel))
        elif rel.startswith('third_party/liquidfun/'):
            pass  # 已停用实验目录
        elif rel.startswith(('app/', 'gradle/', 'third_party/')) or '/' not in rel:
            public.append((p, rel))
        elif rel in [
            'docs/game/formal-1.53/signing-public.json',
            'docs/game/formal-2.14/RELEASE.md',
            'docs/game/formal-2.14/package.json',
            'docs/game/formal-2.14/update-verification.json',
            'docs/game/operations-1.80/PLAY.md',
        ]:
            public.append((p, rel))
        elif rel.startswith('tools/') and (
            p.suffix in ['.cpp', '.hpp', '.h', '.java', '.cmd']
            or re.match(r'(build_|build18|export_|validate|bench|.*map_designs|texture_|widen_|prepare_large|generate_)', p.name)
            or p.name in ['release_signing.py', 'check_formal_release.py', 'publish214.py', 'publish_source214.py']
        ):
            public.append((p, rel))
    return public, art


def run_cmd(cmd, cwd=None, env=None):
    return subprocess.check_output(cmd, cwd=cwd, env=env, text=True, encoding='utf-8', errors='replace')


def cmd_prepare():
    WORK.mkdir(parents=True, exist_ok=True)
    env = get_gh_env()
    try:
        # 1. 克隆或同步干净的隔离公开仓库（完整保留 main 历史）
        if not (REPO_DIR / '.git').is_dir():
            if REPO_DIR.exists():
                shutil.rmtree(REPO_DIR)
            print('[clone] cloning', REPO_URL, '...', flush=True)
            run_cmd(['git', 'clone', '--branch', 'main', '--single-branch', REPO_URL, str(REPO_DIR)], env=env)
        else:
            run_cmd(['git', 'fetch', 'origin', 'main'], cwd=REPO_DIR, env=env)
            run_cmd(['git', 'reset', '--hard', 'origin/main'], cwd=REPO_DIR, env=env)
            run_cmd(['git', 'clean', '-fd'], cwd=REPO_DIR, env=env)

        public, art = collect_files()
        public_rels = {rel for _, rel in public}

        # 2. 同步白名单文件到隔离仓库
        manifest = {}
        copied = 0
        for src, rel in public:
            dst = REPO_DIR / rel
            h = sha256_file(src)
            if not dst.exists() or sha256_file(dst) != h:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                copied += 1
            manifest[rel] = h

        # 3. 清理隔离仓库 app/ 下已被 2.14 移除的旧运行文件
        removed = []
        if (REPO_DIR / 'app').is_dir():
            for existing in list((REPO_DIR / 'app').rglob('*')):
                if existing.is_file():
                    erel = existing.relative_to(REPO_DIR).as_posix()
                    if erel not in public_rels:
                        existing.unlink()
                        removed.append(erel)

        (WORK / 'public-source-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), 'utf-8')
        status_lines = run_cmd(['git', 'status', '--short'], cwd=REPO_DIR, env=env).splitlines()
        print(json.dumps({
            'step': 'prepare_repo',
            'publicFiles': len(public),
            'copiedOrUpdated': copied,
            'removedInApp': len(removed),
            'gitChangedFiles': len(status_lines),
            'sampleChanges': status_lines[:20],
        }, ensure_ascii=False), flush=True)

        # 4. 打包可编辑素材归档 liquidwars-2.14-resources.zip（与 v2.13 格式一致）
        zpath = WORK / 'liquidwars-2.14-resources.zip'
        if not zpath.exists():
            print(f'[zip] packing {len(art)} art files into {zpath.name} ...', flush=True)
            with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED, compresslevel=3) as z:
                for p, rel in art:
                    z.write(p, rel)
            with zipfile.ZipFile(zpath) as z:
                bad = z.testzip()
                assert bad is None, f'Corrupt zip member: {bad}'
        zbytes = zpath.stat().st_size
        assert zbytes < 2_000_000_000, f'Archive exceeds 2GB GitHub limit: {zbytes}'
        zsha = sha256_file(zpath)
        meta = {'name': zpath.name, 'bytes': zbytes, 'sha256': zsha, 'files': len(art)}
        (WORK / 'art-archive.json').write_text(json.dumps(meta, indent=2), 'utf-8')
        (WORK / 'SHA256SUMS.txt').write_text(f'{zsha}  {zpath.name}\n', 'utf-8')
        print(json.dumps({'step': 'archive', **meta}, ensure_ascii=False), flush=True)
    finally:
        env.clear()


def cmd_publish():
    env = get_gh_env()
    try:
        def gh(*args):
            return run_cmd([GH, *args], env=env)

        def git(*args):
            return run_cmd(['git', *args], cwd=REPO_DIR, env=env)

        user = json.loads(gh('api', 'user'))['login']
        assert user == 'zh1414319052-lgtm', f'Unexpected GitHub login: {user}'
        info = json.loads(gh('api', f'repos/{REPO}'))
        assert info['permissions']['push'] and info['default_branch'] == 'main'

        # 1. 提交并推送 main 分支增量源码
        changed = git('status', '--short').splitlines()
        if changed:
            git('add', '-A')
            # 再次核对暂存区零违禁文件
            staged = git('diff', '--cached', '--name-only').splitlines()
            for s in staged:
                assert not s.endswith(SKIP_EXTS) and not s.endswith('local.properties'), f'Forbidden staged file: {s}'
            print(git(
                '-c', 'user.name=HaokeReleaseBot',
                '-c', 'user.email=release@haoke.local',
                'commit', '-m',
                'Release 2.14 (code 87): King Core mode, Half Evaporate active item, 3D fog/storm and Liquid Genes'
            ), flush=True)
            print(git('push', 'origin', 'HEAD:main'), flush=True)
        else:
            print('[git] working tree clean; already pushed', flush=True)

        head = git('rev-parse', 'HEAD').strip()

        # 2. 创建/恢复 v2.14 Release 并上传资源归档 + SHA256SUMS（绝不上传 APK）
        releases = json.loads(gh('api', f'repos/{REPO}/releases'))
        existing = next((r for r in releases if r['tag_name'] == TAG), None)
        meta = json.loads((WORK / 'art-archive.json').read_text('utf-8'))
        zpath = WORK / meta['name']
        sums_path = WORK / 'SHA256SUMS.txt'

        release_notes_text = (
            (DOC / 'RELEASE.md').read_text('utf-8').strip()
            + '\n\n'
            + f'[软件详情与下载 / Download]({HOMEPAGE})\n\n'
            + 'Extract `liquidwars-2.14-resources.zip` at the repository root to restore `art/`. '
            + 'Runtime assets and build source are in Git. Retired `audio-2.07` is not required and is not published.\n\n'
            + '```text\n'
            + sums_path.read_text('utf-8').strip()
            + '\n```\n'
        )
        notes_file = WORK / 'release-notes.md'
        notes_file.write_text(release_notes_text, 'utf-8')

        if not existing:
            print(gh(
                'release', 'create', TAG,
                '--repo', REPO,
                '--target', head,
                '--draft',
                '--title', '液态战争重制版 2.14 · 对应源码',
                '--notes-file', str(notes_file),
            ), flush=True)

        # 上传尚未存在的附件
        rel_now = next(r for r in json.loads(gh('api', f'repos/{REPO}/releases')) if r['tag_name'] == TAG)
        uploaded_names = {a['name'] for a in rel_now.get('assets', [])}
        to_upload = [str(p) for p in (zpath, sums_path) if p.name not in uploaded_names]
        if to_upload:
            print('[upload] uploading', [Path(x).name for x in to_upload], '...', flush=True)
            print(gh('release', 'upload', TAG, *to_upload, '--repo', REPO), flush=True)

        # 3. 核验远端附件大小与服务端 SHA-256 digest 后转正式公开 Release
        rel_after = next(r for r in json.loads(gh('api', f'repos/{REPO}/releases')) if r['tag_name'] == TAG)
        z_asset = next(a for a in rel_after['assets'] if a['name'] == meta['name'])
        assert z_asset['size'] == meta['bytes'], (z_asset['size'], meta['bytes'])
        if z_asset.get('digest'):
            assert z_asset['digest'] == 'sha256:' + meta['sha256'], (z_asset['digest'], meta['sha256'])
        assert not any(a['name'].endswith('.apk') for a in rel_after['assets']), 'APK must never be uploaded to GitHub'

        if rel_after['draft']:
            print(gh('release', 'edit', TAG, '--repo', REPO, '--draft=false', '--latest'), flush=True)

        # 4. 更新 GitHub 仓库 About 简介与主页链接（统一指向浩科详情页）
        new_desc = '液态战争重制版2.14：原版粒子核心、擒王模式、半数蒸发主动道具、开局液态基因、3D远征战争迷雾与风暴收缩；已移除公网账号匹配。GPL源码。'
        print(gh('repo', 'edit', REPO, '--description', new_desc, '--homepage', HOMEPAGE), flush=True)

        # 5. 全面远端回读验证（main commit / README / About / v2.14 release）
        pub_rel = json.loads(gh('api', f'repos/{REPO}/releases/tags/{TAG}'))
        assert not pub_rel['draft']
        remote_head = json.loads(gh('api', f'repos/{REPO}/commits/main'))['sha']
        assert remote_head == head, (remote_head, head)
        remote_readme = base64.b64decode(json.loads(gh('api', f'repos/{REPO}/contents/README.md'))['content']).decode('utf-8-sig')
        assert '2.14 / versionCode 87' in remote_readme
        remote_repo = json.loads(gh('api', f'repos/{REPO}'))
        assert '2.14' in (remote_repo.get('description') or '')
        assert remote_repo.get('homepage') == HOMEPAGE

        record = {
            'verified': True,
            'repo': REPO,
            'repoUrl': f'https://github.com/{REPO}',
            'homepage': remote_repo['homepage'],
            'description': remote_repo['description'],
            'branch': 'main',
            'commit': head,
            'tag': TAG,
            'releaseUrl': pub_rel['html_url'],
            'draft': pub_rel['draft'],
            'readmeSynced': True,
            'aboutSynced': True,
            'apkUploaded': False,
            'assets': [
                {'name': a['name'], 'bytes': a['size'], 'digest': a.get('digest')}
                for a in pub_rel['assets']
            ],
        }
        (DOC / 'github-published.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', 'utf-8')
        print(json.dumps(record, ensure_ascii=False, indent=2), flush=True)
    finally:
        env.clear()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', nargs='?', default='all', choices=['prepare', 'publish', 'all'])
    act = p.parse_args().action
    if act in ('prepare', 'all'):
        cmd_prepare()
    if act in ('publish', 'all'):
        cmd_publish()


if __name__ == '__main__':
    main()
