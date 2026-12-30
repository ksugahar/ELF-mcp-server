"""Shared search: Japanese and everyday English words mapped to the terms the corpora use."""
from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Iterable

# words of a query (Japanese or English) -> terms of the corpora; any one of the terms is a match
_SYNONYMS: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (("電磁石", "electromagnet"), ("electromagnet", "solenoid")),
    (("c型", "cコア", "c形"), ("u-yoke", "yoke", "return-yoke")),
    (("ソレノイド",), ("solenoid",)),
    (("リレー", "継電器"), ("relay",)),
    (("アクチュエータ", "アクチュエーター", "プランジャ"), ("actuator", "plunger")),
    (("ボイスコイル",), ("voice-coil",)),
    (("クラッチ",), ("clutch",)),
    (("渦電流ブレーキ",), ("eddy-current-brake", "brake")),
    (("ブレーキ", "制動"), ("brake",)),
    (("吸引力", "吸着力", "保持力", "電磁力", "推力", "反発力", "attractive force", "pull force", "holding force",
      "attraction"), ("force",)),
    (("ローレンツ力",), ("lorentz", "fixb")),
    (("マクスウェル応力", "応力面"), ("maxwell", "stress")),
    (("トルク",), ("torque",)),
    (("コギング",), ("cogging",)),
    (("渦電流損", "eddy loss"), ("eddy-current loss", "ac-loss", "ac loss", "eddy-current")),
    (("渦電流", "うず電流"), ("eddy-current", "eddy current", "eddy")),
    (("鉄損", "ヒステリシス損"), ("iron loss", "core loss", "loss")),
    (("損失", "発熱"), ("loss",)),
    (("ヒステリシス",), ("hysteresis",)),
    (("誘導加熱", "加熱", "ihヒータ"), ("induction-heating", "induction heating")),
    (("誘導電動機", "誘導機", "誘導モータ", "誘導モーター"), ("induction motor", "induction cage", "induction-cage")),
    (("かご形", "かご型"), ("cage",)),
    (("モーター", "モータ", "電動機", "回転機"), ("motor",)),
    (("発電機", "generator"), ("back-emf", "back emf", "motor")),
    (("同期機", "同期モータ", "同期モーター", "同期電動機"), ("synchronous",)),
    (("表面磁石", "spmモータ"), ("surface-pm", "surface pm", "spm")),
    (("埋込磁石", "埋め込み磁石", "埋込み磁石"), ("interior-pm", "interior pm", "ipm")),
    (("アキシャルギャップ", "アキシャル"), ("axial-flux", "axial flux")),
    (("スイッチトリラクタンス", "srモータ"), ("switched-reluctance", "switched reluctance", "srm")),
    (("リラクタンス",), ("reluctance",)),
    (("ステッピングモータ", "ステッピングモーター", "ステッピング", "ステッパ"), ("stepper",)),
    (("リニアモータ", "リニアモーター", "リニア"), ("linear-motor", "linear motor")),
    (("巻線界磁", "界磁巻線"), ("wound-field", "wound field")),
    (("逆起電力", "誘起電圧", "誘導起電力", "induced voltage"), ("back-emf", "back emf", "emf")),
    (("鎖交磁束", "磁束鎖交"), ("flux-linkage", "flux linkage", "flum")),
    (("相互インダクタンス",), ("mutual-inductance", "mutual inductance")),
    (("自己インダクタンス",), ("self inductance", "inductance")),
    (("漏れインダクタンス", "漏れ磁束", "漏洩磁束"), ("leakage",)),
    (("インダクタンス", "ld/lq", "ldlq"), ("inductance",)),
    (("変圧器", "トランス"), ("transformer",)),
    (("結合係数",), ("coupling",)),
    (("ワイヤレス給電", "非接触給電", "無線給電", "ワイヤレス電力伝送", "wireless charging"),
     ("wpt", "wireless-power-transfer")),
    (("位置ずれ",), ("misalignment",)),
    (("永久磁石", "磁石", "マグネット"), ("permanent-magnet", "permanent magnet", "magnet", "pm")),
    (("減磁",), ("demagnetization", "demag", "hbcn")),
    (("着磁", "磁化方向", "磁化"), ("magnetization",)),
    (("磁気センサ", "ホールセンサ", "ホール素子", "hall sensor", "magnetic sensor"), ("hall-sensor",)),
    (("磁気浮上", "磁気軸受", "maglev"), ("maglev", "bearing")),
    (("磁気歯車", "磁気ギア"), ("magnetic-gear", "magnetic gear")),
    (("磁気分離", "磁選"), ("magnetic-separator", "magnetic separator")),
    (("磁気回路",), ("magnetic-circuit", "magnetic circuit")),
    (("加速器",), ("accelerator",)),
    (("四極", "4極電磁石"), ("quadrupole",)),
    (("偏向電磁石", "二極", "双極"), ("dipole",)),
    (("傾斜磁場", "勾配磁場"), ("gradient-coil", "gradient")),
    (("非破壊検査", "探傷"), ("ndt",)),
    (("遮蔽", "シールド"), ("shield",)),
    (("空隙", "エアギャップ", "ギャップ"), ("air-gap", "air gap", "gap")),
    (("磁束密度", "磁場", "磁界"), ("field", "fiel")),
    (("静電場", "静電界", "静電", "電場", "電界"), ("electrostatic", "elfin")),
    (("静電容量", "コンデンサ", "キャパシタ", "capacitor", "capacitance"), ("capacitor", "electrostatic", "elfin")),
    (("電極", "electrode"), ("electrode", "esc")),
    (("絶縁", "誘電体"), ("dielectric",)),
    (("電子ビーム", "荷電粒子", "粒子", "電子線", "電子レンズ", "electron beam"), ("beam", "charged-particle")),
    (("非線形",), ("nonlinear", "nonl")),
    (("飽和",), ("satur", "nonlinear")),
    (("収束",), ("convergence", "converge")),
    (("周波数",), ("frequency", "freq")),
    (("正弦波", "交流"), ("sinusoidal", "momc")),
    (("過渡", "時間刻み"), ("transient", "time-domain", "time step")),
    (("異方性",), ("anisotrop",)),
    (("積層", "電磁鋼板"), ("lamination", "steel")),
    (("メッシュ", "要素分割"), ("mesh",)),
    (("要素",), ("element",)),
    (("対称",), ("symmetry",)),
    (("回転",), ("rotat", "rotor")),
    (("コイル", "巻線"), ("coil", "winding")),
    (("鉄心", "コア", "ヨーク"), ("core", "yoke")),
    (("電流",), ("current",)),
    (("電圧",), ("voltage",)),
    (("材料", "bh曲線", "b-h曲線"), ("b-h", "material")),
    (("ライセンス", "ドングル"), ("licens", "dongle")),
    (("エラー", "警告"), ("error", "warning")),
)
MAX_QUERY = 300
_STOP = frozenset("""a an and are at be by calculate calculation can compute computing deck do evaluate example find
for from get goal how i in is it like me my need of on or please sample show simulate simulation the to using
want we what with would analyse analyze analysis""".split())
_STOP_JA = frozenset("計算 解析 評価 方法 例題 事例 出力 結果 値 確認 検討 設計 シミュレーション サンプル モデル".split())
_JA_FILLER = re.compile(r"[\u3040-\u309f\u3001\u3002]+")  # hiragana joins the words that matter
_LOOKUP = sorted(((word, terms) for words, terms in _SYNONYMS for word in words), key=lambda row: -len(row[0]))
_TOKEN = re.compile(r"[a-z0-9_.*+/^-]+|[\u30a0-\u30ff\u4e00-\u9fff]+")


@dataclass(frozen=True)
class Word:
    """One word of a query and the terms that count as finding it."""

    text: str
    terms: tuple[str, ...]


def query_words(query: str) -> list[Word]:
    """Split a query into words, longest known phrase first; Japanese needs no spaces."""
    if len(query) > MAX_QUERY:
        raise ValueError(f"the query has {len(query)} characters; the limit is {MAX_QUERY}")
    rest, words = " ".join(query.lower().split()), []
    for phrase, terms in _LOOKUP:
        pattern = rf"(?<![a-z0-9-]){re.escape(phrase)}(?![a-z0-9-])" if phrase.isascii() else re.escape(phrase)
        found = re.search(pattern, rest)
        if found:
            words.append((found.start(), Word(phrase, terms)))
            rest = re.sub(pattern, lambda m: "\n" * len(m.group()), rest)
    for found in _TOKEN.finditer(_JA_FILLER.sub(lambda m: " " * len(m.group()), rest)):
        token = found.group().strip(".,/+")
        if token and token not in _STOP and token not in _STOP_JA and (token.isascii() or len(token) > 1):
            words.append((found.start(), Word(token, _forms(token))))
    unique = {word.terms: word for _, word in sorted(words, key=lambda row: row[0])}
    return list(unique.values())


def _forms(token: str) -> tuple[str, ...]:
    if len(token) > 4 and token.isalpha() and token.endswith("s") and not token.endswith("ss"):
        return (token, token[:-1])
    return (token,)


def in_english(text: str) -> str:
    """The text followed by the corpus terms of its Japanese words and everyday aliases, for keyword rules."""
    known = {word for word, _ in _LOOKUP}
    added = [term for word in query_words(text) if word.text in known and word.text not in word.terms for term in word.terms]
    return " ".join([text, *added])


def _count(term: str, text: str) -> int:
    if len(term) <= 3:  # short terms only as whole words: "pm" is not in "development"
        return len(re.findall(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text)) if term in text else 0
    if term.endswith("magnet"):  # not "magnetic" or "magnetization"
        return len(re.findall(rf"{re.escape(term)}(?!i[cz])", text))
    return text.count(term)


@dataclass(frozen=True)
class Hit:
    key: str
    score: float
    matched: tuple[str, ...]
    missing: tuple[str, ...]
    position: int


def rank(query: str, documents: Iterable[tuple[str, str, str]]) -> list[Hit]:
    """Rank (key, label, body) documents, both texts in lower case.

    Documents with every word come first. Then those that hold at least half of the query by weight
    (a quarter when a word is in the label), where rare words weigh more; a word no document has
    does not count against them.
    """
    words, rows = query_words(query), list(documents)
    if not words or not rows:
        return []
    counts = [[(sum(_count(t, label) for t in w.terms), sum(_count(t, body) for t in w.terms)) for w in words]
              for _, label, body in rows]
    found_in = [sum(1 for row in counts if any(row[i])) for i in range(len(words))]
    weights = [math.log(1.0 + len(rows) / n) if n else 0.0 for n in found_in]
    total = sum(weights)
    hits = []
    for (key, label, body), row in zip(rows, counts):
        have = [any(pair) for pair in row]
        share = 0.25 if any(in_label for in_label, _ in row) else 0.5
        if not any(have) or sum(w for w, h in zip(weights, have) if h) < share * total:
            continue
        score = sum(w * ((3.0 if in_label else 0.0) + math.log1p(in_label + in_body))
                    for w, (in_label, in_body) in zip(weights, row))
        text = f"{label}\n{body}"
        first = min((p for w, h in zip(words, have) if h for p in (text.find(t) for t in w.terms) if p >= 0), default=0)
        hits.append(Hit(key, round(score, 2), tuple(w.text for w, h in zip(words, have) if h),
                        tuple(w.text for w, h in zip(words, have) if not h), first))
    return sorted(hits, key=lambda hit: (len(hit.missing), -hit.score, hit.key))


def snippet(text: str, position: int, separator: str = " | ") -> str:
    """About 300 characters around a hit."""
    start, end = max(0, position - 80), min(len(text), position + 220)
    part = text[start:end].replace("\n", separator).strip()
    return ("..." if start else "") + part + ("..." if end < len(text) else "")
