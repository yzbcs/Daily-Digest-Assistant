"""从合并分类 RSS 读取当日新稿和交叉收录。"""

import re
from datetime import timedelta
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

import requests

from .paper_topics import matched_topics


def fetch_rss_papers(keywords, categories, candidate_pool, ann_date, llm_only):
    url = "https://rss.arxiv.org/rss/" + "+".join(categories)
    response = requests.get(url, timeout=45)
    response.raise_for_status()
    channel = ET.fromstring(response.content).find("channel")
    # RSS 以美东次日零点标记前一晚的公告。
    published = parsedate_to_datetime(channel.findtext("pubDate")).date()
    if published != ann_date + timedelta(days=1):
        raise ValueError(f"RSS 日期 {published} 与公告日 {ann_date} 不符")

    papers = {}
    items = channel.findall("item")
    if not items:
        raise ValueError("RSS 无条目")
    for item in items:
        kind = item.findtext("{*}announce_type")
        if kind not in {"new", "cross"}:
            continue
        paper_id = re.sub(r"v\d+$", "", item.findtext("link").rsplit("/", 1)[-1])
        categories_found = [tag.text for tag in item.findall("category")]
        if paper_id in papers:
            tags = papers[paper_id]["categories"]
            tags.extend(c for c in categories_found if c not in tags)
            continue
        title = " ".join(item.findtext("title").split())
        abstract = " ".join(item.findtext("description", "").partition("Abstract:")[2].split())
        matched = matched_topics(title, abstract, keywords, llm_only)
        if not abstract or not matched:
            continue
        papers[paper_id] = {
            "id": paper_id, "title": title, "abstract": abstract,
            "authors": item.findtext("{*}creator", "").split(", ")[:5],
            "url": f"https://arxiv.org/abs/{paper_id}",
            "pdf_url": f"https://arxiv.org/pdf/{paper_id}",
            "published": published.isoformat(), "categories": categories_found,
            "matched_keywords": matched,
        }
    print(f"      RSS {published}: {len(items)} 条，去重及主题筛选后 {len(papers)} 篇")
    def priority(paper):
        title_hits = matched_topics(paper["title"], "", keywords, llm_only)
        return (len(title_hits), len(paper["matched_keywords"]))

    return sorted(papers.values(), key=priority, reverse=True)[:candidate_pool]
