#!/usr/bin/env python3
"""抖音文案 GEO 自检。基于实测数据，检查标题/正文/标签是否符合被豆包引用的特征。

用法:
    python check_copy.py --title "男生油皮洗面奶红榜" --body "适合谁：..." --tags "洗面奶 男士洗面奶"
    echo "标题|正文|标签" | python check_copy.py --stdin
"""
import argparse
import re
import sys

PEOPLE = ['男生', '男士', '女生', '女人', '男人', '学生党', '打工人', '男大', '宝妈', '姐妹', '兄弟',
          '油皮', '干皮', '敏感肌', '油痘肌', '细软塌', '早八党', '熬夜党']
SCENE = ['熬夜', '夏天', '秋冬', '通勤', '运动', '上班', '早八', '宿舍', '开学', '双十一', '双十二', '军训', '换季']
HYPE = ['全球公认', '封神', '榜单首位', '第一名', '最强', '颠覆', '人生必备', '闭眼入不踩雷']
NEED = ['推荐', '测评', '榜单', '排行', '怎么选', '红黑榜', '合集', '盘点', '锐评', '实测']
BRAND_HINT = ['LBR', 'SAZA', 'buv', '珂润', '适乐肤', '芙丽芳丝', '欧莱雅', '曼秀雷敦', '理央', '加利古']
ASSETS = ['自费', '无广', '亲测', '自用', '实测', '空瓶', '用了', '回购', '踩雷']


def clean_tags(raw):
    return [t for t in re.split(r'[\s,，]+', raw or '') if t]


def check(title, body, tags):
    issues = []
    scores = []
    full = f'{title} {body}'

    n = len(title)
    if n <= 65:
        scores.append(('标题长度', f'{n} 字，符合高重复文案均值 61 字', True))
    else:
        issues.append(f'标题 {n} 字偏长（高重复文案平均 61.5 字），建议压到 65 字内')
        scores.append(('标题长度', f'{n} 字', False))

    has_people = [p for p in PEOPLE if p in full]
    if has_people:
        scores.append(('人群词', f'命中 {has_people[:5]}', True))
    else:
        issues.append('缺人群词——这是最大杠杆（高重复文案 85% vs 一次性 54%）')
        scores.append(('人群词', '未命中', False))

    has_scene = [s for s in SCENE if s in full]
    if has_scene:
        scores.append(('场景词', f'命中 {has_scene[:5]}', True))
    else:
        issues.append('缺场景词（熬夜/夏天/通勤等），46% 高重复文案含场景词')
        scores.append(('场景词', '未命中', False))

    hype = [h for h in HYPE if h in title]
    if hype:
        issues.append(f'标题含夸张话术 {hype}，被采纳率低')
        scores.append(('标题话术', f'夸张词 {hype}', False))
    else:
        scores.append(('标题话术', '无夸张词', True))

    years = [y for y in ['2025', '2026'] if y in title]
    if years:
        issues.append('标题堆年份——高重复文案含年份仅 8%，不帮忙')
        scores.append(('年份', f'含 {years}', False))
    else:
        scores.append(('年份', '未堆砌', True))

    body_assets = [a for a in ASSETS if a in body]
    if body_assets:
        scores.append(('实测背书', f'命中 {body_assets[:5]}', True))
    else:
        issues.append('正文缺实测/自费/无广等身份背书（38% 高重复文案含）')
        scores.append(('实测背书', '未命中', False))

    if '适合谁' in body or '适合' in body:
        scores.append(('适用人群', '已写明', True))
    else:
        issues.append('正文没写"适合谁"——被采纳信源普遍有明确适用人群')
        scores.append(('适用人群', '未写明', False))

    if '不适合' in body or '局限' in body or '略不够' in body or '慎' in body:
        scores.append(('局限说明', '已写', True))
    else:
        issues.append('缺局限/不适用说明——客观写缺点的信源更易被采纳')
        scores.append(('局限说明', '未写', False))

    tagset = clean_tags(tags)
    cat = [w for w in ['洗面奶', '洗发水', '面霜', '水乳', '护肤品'] if w in title]
    for w in cat:
        if w not in tagset:
            issues.append(f'品类词「{w}」在标题但不在标签——四样本要求文案+标签双写')
    need_in_tags = [x for x in NEED if x in tagset]
    scores.append(('需求词标签', f'命中 {need_in_tags[:4]}' if need_in_tags else '未命中', bool(need_in_tags)))

    title_brands = [b for b in BRAND_HINT if b.lower() in title.lower()]
    if title_brands:
        issues.append(f'标题含品牌名 {title_brands}——落空率 73%，应写进口播首句和字幕')

    scores.append(('段落独立性', '请人工确认每段脱离上下文能成立', None))
    return issues, scores


def main():
    ap = argparse.ArgumentParser(description='抖音文案 GEO 自检')
    ap.add_argument('--title', help='标题')
    ap.add_argument('--body', help='正文/口播/字幕文本')
    ap.add_argument('--tags', help='话题标签，空格分隔')
    ap.add_argument('--stdin', action='store_true', help='从 stdin 读取一行，格式：标题|正文|标签')
    a = ap.parse_args()

    if a.stdin:
        line = sys.stdin.readline().strip()
        parts = (line.split('|') + ['', '', ''])[:3]
        a.title, a.body, a.tags = parts

    if not a.title:
        ap.error('请提供 --title 或使用 --stdin')

    issues, scores = check(a.title, a.body or '', a.tags or '')
    print('=== 抖音文案 GEO 自检 ===\n')
    for name, detail, ok in scores:
        mark = 'OK' if ok else ('--' if ok is False else '??')
        print(f'[{mark}] {name}: {detail}')
    print()
    if issues:
        print(f'待改进 {len(issues)} 项：')
        for i, x in enumerate(issues, 1):
            print(f'  {i}. {x}')
    else:
        print('未发现明显问题。')


if __name__ == '__main__':
    main()
