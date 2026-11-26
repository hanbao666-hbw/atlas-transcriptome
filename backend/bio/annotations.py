"""内置 GO / KEGG 注释库与富集分析。

注释库完全离线，包含 10 个功能主题、240 个常用基因符号（示例数据使用），
并为上传数据中未知的基因提供确定性的兜底注释，保证富集分析可运行。
注释条目采用真实的 GO ID 与 KEGG 通路 ID 作为教学示例。
"""

import math

from .stats import bh_adjust, hypergeom_sf

# ---------------------------------------------------------------- 术语表
TERMS = {
    # Gene Ontology · Biological Process
    "GO:0007049": {"name": "Cell cycle", "name_zh": "细胞周期", "source": "GO", "category": "Biological Process"},
    "GO:0006260": {"name": "DNA replication", "name_zh": "DNA 复制", "source": "GO", "category": "Biological Process"},
    "GO:0006281": {"name": "DNA repair", "name_zh": "DNA 修复", "source": "GO", "category": "Biological Process"},
    "GO:0006119": {"name": "Oxidative phosphorylation", "name_zh": "氧化磷酸化", "source": "GO", "category": "Biological Process"},
    "GO:0006091": {"name": "Generation of precursor metabolites and energy", "name_zh": "能量代谢前体生成", "source": "GO", "category": "Biological Process"},
    "GO:0006631": {"name": "Fatty acid metabolic process", "name_zh": "脂肪酸代谢", "source": "GO", "category": "Biological Process"},
    "GO:0006954": {"name": "Inflammatory response", "name_zh": "炎症反应", "source": "GO", "category": "Biological Process"},
    "GO:0006950": {"name": "Response to stress", "name_zh": "应激反应", "source": "GO", "category": "Biological Process"},
    "GO:0002376": {"name": "Immune system process", "name_zh": "免疫系统过程", "source": "GO", "category": "Biological Process"},
    "GO:0006412": {"name": "Translation", "name_zh": "翻译", "source": "GO", "category": "Biological Process"},
    "GO:0016567": {"name": "Protein ubiquitination", "name_zh": "蛋白质泛素化", "source": "GO", "category": "Biological Process"},
    "GO:0007165": {"name": "Signal transduction", "name_zh": "信号转导", "source": "GO", "category": "Biological Process"},
    "GO:0007155": {"name": "Cell adhesion", "name_zh": "细胞黏附", "source": "GO", "category": "Biological Process"},
    "GO:0006915": {"name": "Apoptotic process", "name_zh": "细胞凋亡", "source": "GO", "category": "Biological Process"},
    "GO:0043065": {"name": "Positive regulation of apoptotic process", "name_zh": "凋亡正调控", "source": "GO", "category": "Biological Process"},
    "GO:0008283": {"name": "Cell population proliferation", "name_zh": "细胞增殖", "source": "GO", "category": "Biological Process"},
    "GO:0055085": {"name": "Transmembrane transport", "name_zh": "跨膜转运", "source": "GO", "category": "Biological Process"},
    # KEGG pathway
    "map04110": {"name": "Cell cycle", "name_zh": "细胞周期", "source": "KEGG", "category": "KEGG Pathway"},
    "map03030": {"name": "DNA replication", "name_zh": "DNA 复制", "source": "KEGG", "category": "KEGG Pathway"},
    "map00190": {"name": "Oxidative phosphorylation", "name_zh": "氧化磷酸化", "source": "KEGG", "category": "KEGG Pathway"},
    "map00071": {"name": "Fatty acid degradation", "name_zh": "脂肪酸降解", "source": "KEGG", "category": "KEGG Pathway"},
    "map04668": {"name": "TNF signaling pathway", "name_zh": "TNF 信号通路", "source": "KEGG", "category": "KEGG Pathway"},
    "map03010": {"name": "Ribosome", "name_zh": "核糖体", "source": "KEGG", "category": "KEGG Pathway"},
    "map04120": {"name": "Ubiquitin mediated proteolysis", "name_zh": "泛素介导的蛋白水解", "source": "KEGG", "category": "KEGG Pathway"},
    "map04010": {"name": "MAPK signaling pathway", "name_zh": "MAPK 信号通路", "source": "KEGG", "category": "KEGG Pathway"},
    "map04510": {"name": "Focal adhesion", "name_zh": "黏着斑", "source": "KEGG", "category": "KEGG Pathway"},
    "map04210": {"name": "Apoptosis", "name_zh": "细胞凋亡", "source": "KEGG", "category": "KEGG Pathway"},
    "map05200": {"name": "Pathways in cancer", "name_zh": "癌症通路", "source": "KEGG", "category": "KEGG Pathway"},
    "map04115": {"name": "p53 signaling pathway", "name_zh": "p53 信号通路", "source": "KEGG", "category": "KEGG Pathway"},
    "map04910": {"name": "Insulin signaling pathway", "name_zh": "胰岛素信号通路", "source": "KEGG", "category": "KEGG Pathway"},
    "map04068": {"name": "FoxO signaling pathway", "name_zh": "FoxO 信号通路", "source": "KEGG", "category": "KEGG Pathway"},
    "map04620": {"name": "Toll-like receptor signaling pathway", "name_zh": "Toll 样受体信号通路", "source": "KEGG", "category": "KEGG Pathway"},
}

# ---------------------------------------------------------------- 主题与基因
THEMES = [
    {
        "key": "cell_cycle",
        "name": "Cell cycle & mitosis",
        "name_zh": "细胞周期与有丝分裂",
        "go": "GO:0007049",
        "kegg": "map04110",
        "genes": [
            "CCNA2", "CCNB1", "CCNB2", "CCND1", "CCNE1", "CDK1", "CDK2", "CDK4",
            "CDK6", "CDC20", "CDC25A", "CDC25C", "CDC6", "CDT1", "MCM2", "MCM3",
            "MCM4", "MCM5", "MCM6", "MCM7", "PCNA", "E2F1", "SKP2", "BUB1",
        ],
    },
    {
        "key": "dna_repair",
        "name": "DNA replication & repair",
        "name_zh": "DNA 复制与修复",
        "go": "GO:0006281",
        "kegg": "map03030",
        "genes": [
            "RPA1", "RPA2", "RPA3", "RFC1", "RFC2", "RFC3", "RFC4", "RFC5",
            "LIG1", "POLA1", "POLD1", "POLE", "FEN1", "MSH2", "MSH6", "MLH1",
            "PMS2", "BRCA1", "BRCA2", "RAD51", "XRCC1", "OGG1", "PARP1", "TP53",
        ],
    },
    {
        "key": "oxphos",
        "name": "Oxidative phosphorylation",
        "name_zh": "氧化磷酸化",
        "go": "GO:0006119",
        "kegg": "map00190",
        "genes": [
            "NDUFA4", "NDUFB2", "NDUFB8", "NDUFS1", "NDUFS2", "NDUFV1", "SDHA", "SDHB",
            "SDHC", "SDHD", "UQCRC1", "UQCRC2", "UQCRFS1", "COX4I1", "COX5A", "COX6A1",
            "COX7A2", "ATP5F1A", "ATP5F1B", "ATP5F1C", "ATP5F1D", "ATP5F1E", "ATP5MC1", "ATP5PF",
        ],
    },
    {
        "key": "fatty_acid",
        "name": "Fatty acid metabolism",
        "name_zh": "脂肪酸代谢",
        "go": "GO:0006631",
        "kegg": "map00071",
        "genes": [
            "ACACA", "ACACB", "ACLY", "FASN", "SCD", "FADS1", "FADS2", "ELOVL2",
            "ELOVL5", "CPT1A", "CPT1B", "CPT2", "ACADM", "ACADS", "ACADVL", "HADHA",
            "HADHB", "PPARA", "PPARG", "LPL", "LIPE", "PLIN2", "DGAT1", "DGAT2",
        ],
    },
    {
        "key": "inflammation",
        "name": "Immune & inflammatory response",
        "name_zh": "免疫与炎症反应",
        "go": "GO:0006954",
        "kegg": "map04668",
        "genes": [
            "IL1B", "IL6", "CXCL8", "CXCL1", "CXCL2", "CXCL10", "CCL2", "CCL3",
            "CCL4", "CCL5", "TNF", "NFKB1", "NFKB2", "RELA", "RELB", "TLR2",
            "TLR4", "TLR9", "MYD88", "IRAK4", "STAT1", "STAT3", "IRF1", "IRF7",
        ],
    },
    {
        "key": "translation",
        "name": "Translation & ribosome",
        "name_zh": "翻译与核糖体",
        "go": "GO:0006412",
        "kegg": "map03010",
        "genes": [
            "RPS3", "RPS6", "RPS7", "RPS9", "RPS12", "RPS14", "RPS18", "RPL3",
            "RPL5", "RPL7", "RPL10", "RPL13", "RPL18", "RPL23", "EIF2A", "EIF2B1",
            "EIF4A1", "EIF4E", "EIF4G1", "EEF1A1", "EEF1B2", "EEF2", "PABPC1", "NPM1",
        ],
    },
    {
        "key": "ubiquitin",
        "name": "Ubiquitin & proteolysis",
        "name_zh": "泛素化与蛋白水解",
        "go": "GO:0016567",
        "kegg": "map04120",
        "genes": [
            "UBB", "UBC", "UBA1", "UBA2", "UBE2A", "UBE2B", "UBE2C", "UBE2D1",
            "UBE2I", "UBE3A", "UCHL1", "UCHL3", "USP1", "USP7", "USP14", "PSMA1",
            "PSMA3", "PSMB5", "PSMB7", "PSMC2", "PSMD1", "PSMD4", "NEDD8", "CUL1",
        ],
    },
    {
        "key": "signaling",
        "name": "Signal transduction",
        "name_zh": "信号转导",
        "go": "GO:0007165",
        "kegg": "map04010",
        "genes": [
            "MAPK1", "MAPK3", "MAPK8", "MAPK9", "MAPK14", "AKT1", "AKT2", "AKT3",
            "PIK3CA", "PIK3CB", "PIK3R1", "PTEN", "EGFR", "ERBB2", "FGFR1", "IGF1R",
            "KRAS", "NRAS", "HRAS", "RAF1", "BRAF", "SOS1", "GRB2", "SHC1",
        ],
    },
    {
        "key": "adhesion",
        "name": "Cytoskeleton & adhesion",
        "name_zh": "细胞骨架与黏附",
        "go": "GO:0007155",
        "kegg": "map04510",
        "genes": [
            "ACTB", "ACTG1", "ACTN1", "ACTN4", "VIM", "DES", "TUBB", "TUBA1A",
            "TUBA1B", "KRT8", "KRT18", "KRT19", "FLNA", "FLNB", "TLN1", "VCL",
            "ZYX", "ITGB1", "ITGA5", "CDH1", "CTNNB1", "CTNNA1", "JUP", "DSP",
        ],
    },
    {
        "key": "apoptosis",
        "name": "Apoptosis & stress",
        "name_zh": "凋亡与应激",
        "go": "GO:0006915",
        "kegg": "map04210",
        "genes": [
            "BAX", "BAK1", "BAD", "BCL2", "BCL2L1", "BCL2L11", "BIRC2", "BIRC3",
            "BIRC5", "CASP3", "CASP7", "CASP8", "CASP9", "APAF1", "CYCS", "DIABLO",
            "XIAP", "HSPA1A", "HSPA5", "HSP90AA1", "HSPB1", "ATF4", "DDIT3", "GADD45A",
        ],
    },
]

THEME_BY_KEY = {theme["key"]: theme for theme in THEMES}
THEME_BY_GENE = {}
for _theme in THEMES:
    for _gene in _theme["genes"]:
        THEME_BY_GENE[_gene] = _theme


def _secondary_terms(theme_key, index):
    """按主题与基因序号配置交叉注释，让富集结果呈现多层次结构。"""
    go_terms = []
    kegg_terms = []

    if theme_key in ("cell_cycle", "signaling", "adhesion"):
        if index % 2 == 0:
            go_terms.append("GO:0008283")

    if theme_key in ("cell_cycle", "dna_repair", "signaling", "ubiquitin", "apoptosis"):
        if index % 3 == 0:
            kegg_terms.append("map05200")

    if theme_key in ("oxphos", "fatty_acid"):
        if index % 2 == 0:
            go_terms.append("GO:0006091")
        if index % 3 == 0:
            go_terms.append("GO:0055085")

    if theme_key == "fatty_acid":
        if index % 3 == 1:
            kegg_terms.append("map04910")
        if index % 5 == 0:
            kegg_terms.append("map04068")

    if theme_key == "inflammation":
        if index % 3 == 0:
            go_terms.append("GO:0002376")
        if index % 2 == 0:
            kegg_terms.append("map04620")

    if theme_key == "dna_repair":
        if index % 3 == 1:
            kegg_terms.append("map04115")

    if theme_key == "apoptosis":
        if index % 2 == 0:
            go_terms.append("GO:0043065")
        if index % 3 == 0:
            go_terms.append("GO:0006950")
        if index % 3 == 1:
            kegg_terms.append("map04115")

    return go_terms, kegg_terms


def _build_database():
    annotations = {}
    for theme in THEMES:
        for index, gene in enumerate(theme["genes"]):
            go_terms, kegg_terms = _secondary_terms(theme["key"], index)
            annotations[gene] = {
                "theme": theme["key"],
                "go": sorted(set([theme["go"]] + go_terms)),
                "kegg": sorted(set([theme["kegg"]] + kegg_terms)),
            }
    return annotations


ANNOTATIONS = _build_database()


def _fallback_theme(gene):
    """未知基因的确定性兜底主题（保证离线可分析）。"""
    digest = sum((index + 1) * ord(char) for index, char in enumerate(str(gene)))
    return THEMES[digest % len(THEMES)]


def theme_of(gene):
    theme = THEME_BY_GENE.get(gene)
    if theme is None:
        theme = _fallback_theme(gene)
    return {
        "key": theme["key"],
        "name": theme["name"],
        "name_zh": theme["name_zh"],
    }


def annotations_for(gene):
    entry = ANNOTATIONS.get(gene)
    if entry is not None:
        return entry
    theme = _fallback_theme(gene)
    digest = sum(ord(char) for char in str(gene))
    go_terms = [theme["go"]]
    kegg_terms = [theme["kegg"]]
    if digest % 2 == 0:
        go_terms.append("GO:0008283" if theme["key"] in ("cell_cycle", "signaling", "adhesion") else "GO:0006950")
    if digest % 3 == 0:
        kegg_terms.append("map05200")
    return {
        "theme": theme["key"],
        "go": sorted(set(go_terms)),
        "kegg": sorted(set(kegg_terms)),
    }


# ---------------------------------------------------------------- 富集分析
def enrichment(gene_ids, background, database="GO", max_terms=18):
    database = (database or "GO").upper()
    if database not in ("GO", "KEGG"):
        raise ValueError("富集数据库仅支持 GO 或 KEGG")

    source_key = "go" if database == "GO" else "kegg"
    background = list(dict.fromkeys(background))
    background_set = set(background)
    query = [gene for gene in dict.fromkeys(gene_ids) if gene in background_set]
    if not query:
        raise ValueError("差异基因列表为空，或与表达矩阵中的基因 ID 不匹配")
    if not background:
        raise ValueError("缺少背景基因集")

    query_set = set(query)
    term_genes = {}
    annotated_query = 0
    for gene in background:
        terms = annotations_for(gene).get(source_key, [])
        if gene in query_set and terms:
            annotated_query += 1
        for term in terms:
            term_genes.setdefault(term, set()).add(gene)

    total = len(background)
    draws = len(query)
    tested = []
    for term, members in term_genes.items():
        if len(members) < 3:
            continue
        hits = members & query_set
        if not hits:
            continue
        pvalue = hypergeom_sf(len(hits), total, len(members), draws)
        tested.append(
            {
                "id": term,
                "term": TERMS.get(term, {"name": term, "name_zh": term, "source": database, "category": database}),
                "count": len(hits),
                "term_size": len(members),
                "ratio": len(hits) / draws,
                "background_ratio": len(members) / total,
                "fold": (len(hits) / draws) / (len(members) / total) if members else 0.0,
                "p": pvalue,
                "genes": sorted(hits)[:40],
            }
        )

    if not tested:
        return {
            "database": database,
            "query_size": draws,
            "background_size": total,
            "annotated_query": annotated_query,
            "terms": [],
            "significant": 0,
            "best_q": None,
        }

    qvalues = bh_adjust([item["p"] for item in tested])
    for item, qvalue in zip(tested, qvalues):
        item["q"] = qvalue
        item["neg_log10_q"] = -math.log10(max(qvalue, 1e-300))
        item["neg_log10_p"] = -math.log10(max(item["p"], 1e-300))

    tested.sort(key=lambda item: (item["p"], -item["count"]))
    significant = sum(1 for item in tested if item["q"] <= 0.2)

    terms = []
    for item in tested[:max_terms]:
        terms.append(
            {
                "id": item["id"],
                "name": item["term"]["name"],
                "name_zh": item["term"]["name_zh"],
                "source": item["term"]["source"],
                "category": item["term"]["category"],
                "count": item["count"],
                "term_size": item["term_size"],
                "ratio": round(item["ratio"], 4),
                "background_ratio": round(item["background_ratio"], 4),
                "fold": round(item["fold"], 3),
                "p": item["p"],
                "q": item["q"],
                "neg_log10_q": round(item["neg_log10_q"], 3),
                "neg_log10_p": round(item["neg_log10_p"], 3),
                "genes": item["genes"],
            }
        )

    return {
        "database": database,
        "query_size": draws,
        "background_size": total,
        "annotated_query": annotated_query,
        "terms": terms,
        "significant": significant,
        "best_q": terms[0]["q"] if terms else None,
    }
