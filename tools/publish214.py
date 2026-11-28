"""液态战争重制版 2.14 正式版：网站资料同步 + 客户端签名更新原子发布 + Ed25519 验签回读。

默认只读 status；支持子命令：
  catalog  — 先更新网站目录中英文简介/短简介/安装说明/2.14 包信息（严格保留原下载链接、五图、视频、文章、源码地址）
  prepare  — 核验本机 2.14 正式包大小/SHA-256/证书，按 OpenAPI Schema 校验生成幂等发布请求
  publish  — 调用 POST /api/v1/software/f2a585b84fbf5b85/client-updates (action=update-and-publish) 原子发布 2.14/code87
  verify   — 拉取公开 v1 feed 用客户端内嵌 Ed25519 公钥验签，并核对网站目录字段完整无损
"""
import argparse
import base64
import copy
import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'build/publish-2.14'
DOC = ROOT / 'docs/game/formal-2.14'
APK = ROOT.parent / '液态战争重制版_2.14_Android.apk'

ID = 'f2a585b84fbf5b85'
API = '/api/v1/software/' + ID
APP = 'com.xenris.liquidwarsos.haoke'
FEED = '/api/client-updates/v1/' + APP + '/stable'
OP = 'liquidwars214-stable-publish-20261128'

EXPECTED_VERSION_NAME = '2.14'
EXPECTED_VERSION_CODE = 87
EXPECTED_APK_BYTES = 674609089
EXPECTED_APK_SHA256 = '5fae54bb4ddf6e1149f08d91e8cb618684e38f420215775fe271d22bc47905c7'
EXPECTED_CERT_SHA256 = '4ca5a614020e7b450a504fbf2fec33242ad071d25443604a3b8dae7c0801aede'
EXPECTED_ABIS = ['arm64-v8a', 'armeabi-v7a', 'x86', 'x86_64']

sys.path.insert(0, str(Path.home() / '.claude/skills/apk-remote-popup/scripts'))
from website_credentials import request

# ---------- 2.14 中英文发布文案（全部基于真实构建与真机/模拟器验收事实，零未验证能力，零末尾外链） ----------
SUBTITLE_ZH = '经典粒子战场、擒王模式、半数蒸发与3D远征'
SUBTITLE_EN = 'Particle battles, King Core, Half Evaporate and 3D Expedition'

DESC_ZH = (
    '《液态战争重制版》（Liquid Wars OS）是一款面向安卓设备的开源即时策略游戏，保留原版粒子流动、地形包围与吞噬核心，提供2D经典、大地图、观战AI与Godot 3D本地远征。'
    '2.14正式版在2D经典与3D远征中同步新增四大可选战术玩法：擒王模式（每队自带双倍防御与翻倍血量王核，吞噬敌王核令其全军归降）、'
    '开局液态基因三选一（高粘稠护甲/疾速汞流/嗜血虹吸/破冰抗性/溃散威慑）、3D战略地形与残局潮汐风暴安全圈收缩，以及3D实时流动战争迷雾云层。'
    '原“死亡时间”重做更名为“半数蒸发”主动道具，进入右下第4主动槽（叠10个、冷却45秒），一键削减场上非无敌敌军50%粒子并保留王核，经典与3D通用；2D道具图鉴支持一键沙盒试用。'
    '同签覆盖安装保留原有设置，请勿先卸载或清数据。经典模式保留Wi-Fi局域网与蓝牙联机，公网账号与匹配保持移除，3D仍为本地AI。'
    '赞赏仅用于支持开发与后续服务器预算，不提供游戏权益。2.14正式版已由作者上传至原网盘入口，GPL对应源码已提供。'
)

DESC_EN = (
    'Liquid Wars OS is an open-source real-time fluid strategy game for Android featuring 2D classic battles, large maps, AI spectating and Godot 3D local Expedition. '
    'Version 2.14 adds four optional modes across 2D and 3D: King Core (doubled defense and HP; capturing a rival King converts their whole army), '
    'Opening Liquid Genes (pick 1 of 3 passive traits), 3D terrain bonuses with a shrinking tidal storm circle, and dynamic fog-of-war clouds. '
    'Death Time is reworked into Half Evaporate in the 4th active slot (stacks to 10, 45s cooldown), cutting non-invincible enemies by 50% while preserving King Cores. '
    'The 2D item guide adds Sandbox Tryout. Same-signature upgrades keep settings; do not uninstall or clear data. Classic retains local Wi-Fi/Bluetooth; public accounts stay removed. '
    'The 2.14 APK has been uploaded to the existing cloud-drive links; GPL source is available.'
)

NOTES_ZH = (
    '2.14正式版：\n'
    '• 新增四大可选战术玩法：擒王模式（强化双倍防御/翻倍血量王核，吞噬敌王核令其全军归降）、开局液态基因三选一、3D战略地形与潮汐风暴收缩圈、3D流动战争迷雾云层。\n'
    '• 原“死亡时间”重做更名为“半数蒸发”主动道具，入右下第4槽（冷却45秒），一键削减场上非无敌敌军一半数量并保留王核，经典与3D通用。\n'
    '• 2D道具图鉴新增“沙盒试用”入口；打磨3D粒子渲染、特效与四槽HUD防遮挡，并补齐内置中文字库。\n'
    '• 沿用原包名与正式证书，直接覆盖安装保留原有设置，请勿先卸载或清数据；公网账号与匹配保持移除。'
)

NOTES_EN = (
    '2.14 release:\n'
    '• Four optional tactical modes: King Core (doubled defense/HP; capturing a rival King converts their entire army), Opening Liquid Genes (pick 1 of 3), 3D terrain bonuses with shrinking tidal storm, and dynamic 3D fog-of-war clouds.\n'
    '• Reworked Death Time into the Half Evaporate active item in the 4th slot (45s cooldown), cutting non-invincible enemies by 50% while preserving King Cores across 2D and 3D.\n'
    '• Added Sandbox Tryout in the 2D item guide, refined 3D visuals/HUD spacing, and updated embedded Chinese font subsets.\n'
    '• Same package identity and certificate; install over existing official builds without uninstalling or clearing data. Public accounts/matchmaking stay removed.'
)

INSTALL_ZH = (
    f'正式包com.xenris.liquidwarsos.haoke，2.14/code87，沿用原正式证书。直接覆盖安装保留原设置，请勿先卸载或清数据；独立QA包数据不自动迁移。'
    f'{EXPECTED_APK_BYTES}字节（约643.36 MiB）；SHA-256：{EXPECTED_APK_SHA256}。'
    f'作者已确认上传2.14正式版，原网盘入口不变，下载时请核对文件版本。'
    f'已完成MuMu模拟器（Android 15）与OnePlus PKG110实体真机实跑验收（擒王模式、半数蒸发、3D迷雾风暴与开局基因均正常运行）。'
)

INSTALL_EN = (
    f'Official package com.xenris.liquidwarsos.haoke, 2.14/code87, same release certificate. Install over the existing official app without uninstalling or clearing data; separate QA data does not migrate. '
    f'{EXPECTED_APK_BYTES} bytes (~643.36 MiB); SHA-256 {EXPECTED_APK_SHA256}. '
    f'The author confirmed uploading 2.14 to the existing cloud-drive links; verify the file version when downloading. '
    f'Verified on MuMu emulator (Android 15) and OnePlus PKG110 physical device across King Core, Half Evaporate, 3D fog/storm and Liquid Genes.'
)


def read_json(path):
    return json.loads(path.read_text('utf-8'))


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', 'utf-8')


def api(path, method='GET', body=None):
    status, raw = request(path, method=method, body=body)
    if status != 200:
        raise RuntimeError(f'{method} {path}: HTTP {status}; {raw.decode("utf-8", "replace")[:450]}')
    return json.loads(raw)


def fetch_openapi():
    p = WORK / 'openapi.json'
    if not p.exists():
        save_json(p, api('/api/openapi.json'))
    return read_json(p)


def editable(value, schema):
    if isinstance(value, dict) and 'properties' in schema:
        return {k: editable(v, schema['properties'][k]) for k, v in value.items()
                if k in schema['properties'] and not schema['properties'][k].get('readOnly')}
    if isinstance(value, list) and 'items' in schema:
        return [editable(v, schema['items']) for v in value]
    return value


def verify_local_apk():
    assert APK.is_file(), f'APK not found: {APK}'
    size = APK.stat().st_size
    assert size == EXPECTED_APK_BYTES, (size, EXPECTED_APK_BYTES)
    with APK.open('rb') as f:
        sha = hashlib.file_digest(f, 'sha256').hexdigest()
    assert sha == EXPECTED_APK_SHA256, (sha, EXPECTED_APK_SHA256)
    pkg_meta = {
        'versionName': EXPECTED_VERSION_NAME,
        'versionCode': EXPECTED_VERSION_CODE,
        'applicationId': APP,
        'bytes': size,
        'apkSha256': sha,
        'certificateSha256': EXPECTED_CERT_SHA256,
        'minSdk': 26,
        'abis': EXPECTED_ABIS,
        'apkFile': APK.name,
    }
    save_json(DOC / 'package.json', pkg_meta)
    return pkg_meta


def cmd_catalog():
    verify_local_apk()
    # 严格字数边界检查（遵守网站 API 字符上限）
    assert len(SUBTITLE_ZH) <= 70 and len(SUBTITLE_EN) <= 70
    assert len(DESC_ZH) <= 1000 and len(DESC_EN) <= 1000
    assert 'Liquid Wars OS' in DESC_ZH, '中文正文必须包含官方英文原名'
    assert 'http://' not in DESC_ZH and 'https://' not in DESC_ZH

    openapi = fetch_openapi()
    item = api(API)['item']
    save_json(WORK / 'catalog-before.json', item)
    assert item['id'] == ID and item['platformEditions']['android'] == 'haoke_optimized'
    before_feed = api(FEED)

    put_schema = openapi['paths']['/api/v1/software/{id}']['put']['requestBody']['content']['application/json']['schema']
    releases = editable(copy.deepcopy(item['platformReleases']), put_schema['properties']['platformReleases'])
    rel = next(x for x in releases if x['platform'] == 'android')
    old = next(x for x in item['platformReleases'] if x['platform'] == 'android')

    rel.update(
        version=EXPECTED_VERSION_NAME,
        releaseNotes=NOTES_ZH,
        releaseNotesEn=NOTES_EN,
        installationNotes=INSTALL_ZH,
        installationNotesEn=INSTALL_EN,
    )
    for p in rel.get('packages', []):
        if p['id'] == 'android-universal':
            p['fileSize'] = f'{EXPECTED_APK_BYTES} bytes'
            p['channel'] = 'Release 2.14'

    # 严格断言：原下载链接、五图、源码地址与其他平台零改动，videos/articles 条目 id/url 完整保留（只读子字段由 editable 过滤，PUT 后回读核对全等）
    for k in ['url', 'quarkUrl', 'baiduUrl', 'screenshots', 'sourceCodeUrl']:
        assert rel.get(k) == old.get(k), f'Protected field mutated: {k}'
    for k in ['videos', 'articles']:
        assert [x.get('url') for x in rel.get(k, [])] == [x.get('url') for x in old.get(k, [])], f'Protected list mutated: {k}'
    for x in item['platformReleases']:
        if x['platform'] != 'android':
            assert next(r for r in releases if r['platform'] == x['platform']) == x

    body = {
        'expectedRevision': item['revision'],
        'subtitle': SUBTITLE_ZH,
        'subtitleEn': SUBTITLE_EN,
        'description': DESC_ZH,
        'descriptionEn': DESC_EN,
        'priceModel': 'free',
        'sourceModel': 'open',
        'chineseSupport': 'yes',
        'offlineSupport': 'partial',
        'platformReleases': releases,
    }
    save_json(WORK / 'catalog-request.json', body)
    if all(item.get(k) == v for k, v in body.items() if k != 'expectedRevision'):
        print('Catalog already up to date, revision:', item['revision'])
        return

    res = api(API, 'PUT', body)
    save_json(WORK / 'catalog-put-response.json', res)
    after = api(API)['item']
    assert after['revision'] > item['revision']
    a = next(x for x in after['platformReleases'] if x['platform'] == 'android')
    assert a['version'] == EXPECTED_VERSION_NAME
    for k in ['url', 'quarkUrl', 'baiduUrl', 'screenshots', 'videos', 'articles', 'sourceCodeUrl']:
        assert a.get(k) == old.get(k), f'Post-PUT mismatch: {k}'
    assert api(FEED)['payload'] == before_feed['payload'], 'Catalog PUT must not alter client feed'
    save_json(WORK / 'catalog-after.json', after)
    print(json.dumps({
        'step': 'catalog',
        'softwareId': ID,
        'oldRevision': item['revision'],
        'newRevision': after['revision'],
        'version': a['version'],
        'downloadLinksPreserved': True,
        'screenshotsPreserved': len(a['screenshots']),
    }, ensure_ascii=False))


def cmd_prepare():
    pkg = verify_local_apk()
    openapi = fetch_openapi()
    item = api(API)['item']
    binding = api(API + '/client-updates')
    binding2 = api(API + '/client-updates?platform=Android')
    assert binding['eligible'] and binding['bound'], 'v1 binding missing'
    assert not binding2['bound'], 'Unexpected v2 binding; inspect before publishing'
    state = next(s for s in binding['states'] if s['channel'] == 'stable')
    assert state['applicationId'] == APP
    assert state['maxVersionCode'] < EXPECTED_VERSION_CODE, f'Already at versionCode {state["maxVersionCode"]}'
    assert binding['configuration']['stableCertificateSha256'] == pkg['certificateSha256']

    rel = next(r for r in item['platformReleases'] if r['platform'] == 'android')
    assert rel['version'] == EXPECTED_VERSION_NAME, 'Run catalog first so releaseNotes/version are synced'
    body = {
        'action': 'update-and-publish',
        'platform': 'Android',
        'operationId': OP,
        'expectedSoftwareRevision': item['revision'],
        'expectedFeedRevisions': {'v1': state['revision']},
        'release': {
            'applicationId': APP,
            'channel': 'stable',
            'releaseId': 'android-2-14-87',
            'versionCode': EXPECTED_VERSION_CODE,
            'versionName': EXPECTED_VERSION_NAME,
            'notes': {'zh': NOTES_ZH, 'en': NOTES_EN},
            'identity': {'kind': 'android', 'certificateSha256': pkg['certificateSha256']},
            'artifact': {
                'distribution': 'direct',
                'sha256': pkg['apkSha256'],
                'sizeBytes': pkg['bytes'],
                'minOS': '26',
                'architectures': EXPECTED_ABIS,
            },
        },
    }
    import jsonschema
    jsonschema.validate(body, openapi['components']['schemas']['ClientUpdateOneStepRequest'])
    dst = DOC / 'publication-request.json'
    save_json(dst, body)
    print(json.dumps({
        'step': 'prepare',
        'operationId': OP,
        'expectedSoftwareRevision': item['revision'],
        'expectedFeedV1Revision': state['revision'],
        'version': f'{EXPECTED_VERSION_NAME}/{EXPECTED_VERSION_CODE}',
        'schemaValid': True,
    }, ensure_ascii=False))


def cmd_publish():
    body = read_json(DOC / 'publication-request.json')
    assert body['operationId'] == OP and body['release']['versionCode'] == EXPECTED_VERSION_CODE
    current = json.loads(base64.b64decode(api(FEED)['payload']))
    if (current.get('release') or {}).get('versionCode') == EXPECTED_VERSION_CODE:
        print('Already published 2.14/code87; no repeat write')
        return
    receipt = api(API + '/client-updates', 'POST', body)
    save_json(DOC / 'publication-receipt.json', receipt)
    assert receipt.get('ok') is True
    assert receipt.get('artifactVerification', {}).get('remoteVerified') is False
    print(json.dumps({
        'step': 'publish',
        'ok': receipt['ok'],
        'software': receipt.get('software'),
        'remoteVerified': receipt['artifactVerification']['remoteVerified'],
    }, ensure_ascii=False))


def cmd_verify():
    e = api(FEED)
    client = (ROOT / 'app/src/main/java/com/xenris/liquidwarsos/updates/HaokeUpdateController.java').read_text('utf-8')
    key = re.search(r'PUBLIC_KEY = "([^"]+)', client).group(1)
    kid = re.search(r'KEY_ID = "([^"]+)', client).group(1)
    assert e['algorithm'] == 'Ed25519' and e['keyId'] == kid, (e['algorithm'], e['keyId'], kid)
    data = base64.b64decode(e['payload'])
    Ed25519PublicKey.from_public_bytes(base64.b64decode(key)).verify(base64.b64decode(e['signature']), data)
    payload = json.loads(data)
    assert payload['applicationId'] == APP and payload['channel'] == 'stable' and payload['status'] == 'published'
    now = datetime.datetime.now(datetime.timezone.utc)
    assert datetime.datetime.fromisoformat(payload['expiresAt'].replace('Z', '+00:00')) > now
    rel = payload['release']
    pkg = read_json(DOC / 'package.json')
    assert rel['versionName'] == EXPECTED_VERSION_NAME and rel['versionCode'] == EXPECTED_VERSION_CODE
    assert rel['apkSha256'] == pkg['apkSha256'] and rel['sizeBytes'] == pkg['bytes']
    assert rel['certificateSha256'] == pkg['certificateSha256'] and rel['minSdk'] == 26
    assert rel['abis'] == EXPECTED_ABIS

    item = api(API)['item']
    android = next(r for r in item['platformReleases'] if r['platform'] == 'android')
    before = read_json(WORK / 'catalog-before.json')
    old = next(r for r in before['platformReleases'] if r['platform'] == 'android')
    assert android['version'] == EXPECTED_VERSION_NAME
    for k in ['url', 'quarkUrl', 'baiduUrl', 'screenshots', 'videos', 'articles', 'sourceCodeUrl']:
        assert old.get(k) == android.get(k), f'Verify mismatch: {k}'

    save_json(DOC / 'published-feed.json', e)
    record = {
        'verified': True,
        'softwareId': ID,
        'detailUrl': f'https://www.haoke.org/software/{ID}',
        'applicationId': APP,
        'channel': 'stable',
        'feedRevision': payload['revision'],
        'status': payload['status'],
        'serverVersion': rel['versionName'],
        'serverVersionCode': rel['versionCode'],
        'pageUrl': rel.get('pageUrl'),
        'expiresAt': payload['expiresAt'],
        'publicKeyMatchesClient': True,
        'signatureVerified': True,
        'notification214': 'PUBLISHED',
        'downloadLinksPreserved': True,
        'artifactRemoteVerified': False,
        'catalogRevision': item['revision'],
        'checkedAt': now.isoformat(),
    }
    save_json(DOC / 'update-verification.json', record)
    save_json(DOC / 'catalog-sync.json', record | {'platform': 'android', 'version': EXPECTED_VERSION_NAME})
    print(json.dumps(record, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', nargs='?', default='status', choices=['status', 'catalog', 'prepare', 'publish', 'verify', 'all'])
    act = p.parse_args().action
    if act == 'status':
        item = api(API)['item']
        print(json.dumps({'softwareId': ID, 'revision': item['revision'], 'binding': api(API + '/client-updates')['states']}, ensure_ascii=False))
    elif act == 'all':
        cmd_catalog()
        cmd_prepare()
        cmd_publish()
        cmd_verify()
    else:
        {'catalog': cmd_catalog, 'prepare': cmd_prepare, 'publish': cmd_publish, 'verify': cmd_verify}[act]()


if __name__ == '__main__':
    main()
