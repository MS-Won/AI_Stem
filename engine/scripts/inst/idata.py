"""악기 하나(피아노·기타·현악) 분리 학습·평가용 합성 믹스 (연구소 2026-12-09, 현악 sdata.py와 같은 방식).

입력 = 지금 Stem '그 밖'(+ 보컬 찌꺼기)과 비슷한 반주, 목표 = 한 악기.
데이터는 상업 사용이 확인된 것만(라이선스 원문 확인: docs/company/legal/2026-12-09-piano-guitar-license.md)
- Musopen 피아노 실연(슈베르트 PD Mark, 쇼팽 CC0, Goldberg PD) / Musopen 현악 4중주(PD Mark)
- EnsembleSet(CC BY 4.0), Slakh2100(CC BY 4.0), VocalSet(CC BY 4.0)
- 기타(guitar_npy, 있을 때만): GuitarSet(어쿠스틱, CC BY 4.0), Guitar-TECHS(일렉, CC BY 4.0), EGFxSet(일렉, CC BY 4.0)

혼동 상대(12-09 청취 판정 r1 반영)
- 피아노: 6s 피아노는 기타가 섞이고, 피아노가 없는 곳(Raise you up 후반)에서 기타 섞인 소리를 냄
  → '목표 없음' 22%, 기타(실연·Slakh)를 혼동 상대로 자주, 현악·합창·리드 보컬도.
- 기타: 6s 기타는 현악 트레몰로를 가져감 → Musopen 4중주·Slakh 트레몰로 현악을 혼동 상대로 자주.
- 현악(str6): str5가 리드(보컬)를 현악으로 가져감 → 리드 보컬(VocalSet 독창, 비브라토 긴 음) 혼동 상대.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "strings"))
sys.path.insert(0, str(HERE.parent / "overnight"))
import ft_common as F  # noqa: E402
import sdata as SD  # noqa: E402
from sdata import _fit, _ld, reverb, rms, seg, shelf_eq  # noqa: E402

SR = 44100
SN = SD.SN
GN = F.ENGINE / "out" / "data" / "guitar_npy"

PIANO_PROGRAMS = {"Acoustic Grand Piano", "Bright Acoustic Piano", "Electric Grand Piano", "Honky-tonk Piano"}
KEYS_SKIP = {"Electric Piano 1", "Electric Piano 2", "Clavinet", "Harpsichord"}  # 피아노인지 애매(전자피아노 등) → 피아노 학습에서는 아예 안 씀
SYNTH_STR_SKIP = {"Synth Strings 1", "Synth Strings 2"}
NO_ACC = {"Drums", "Bass"}

GW = {"gset": 0.3, "techs_mic": 0.3, "techs_di": 0.25, "egfx": 0.15}  # 실연 기타 세트 비중
TASK = "piano"
GTR_CONF_P = 0.45
NONE_P = 0.22  # 목표 악기가 없는 예(오검출 방지)
LEAD_P = 0.2
CHOIR_P = 0.2
# gtr2(12-10 대표 청취 r1): 보헤미안 일렉 솔로를 못 뽑고, 피아노를 기타로 착각(3곡). 환경변수 GTR_RECIPE=2로 켬(워커 프로세스에도 전달).
GTR2 = os.environ.get("GTR_RECIPE") == "2"
LEADGTR_P = 0.35   # 기타 목표 중 '일렉 리드·솔로'(디스토션, 앞에 크게) 비율
PNONE_P = 0.12     # '피아노가 주인이고 기타 없음' 예 비율(조용해야 한다)
# pno2(12-23 대표 승인): pno1은 실제 팝·합창곡 반주 피아노(카레·겟세마네)를 '그 밖'에 남긴다 → 팝 반주 피아노 정답
# (POP909 MIT + Salamander CC BY 3.0, prep_poppiano.py)을 목표의 40%로, 기타 혼동 비중은 0.45 → 0.35. 환경변수 PNO_RECIPE=2로 켬.
PNO2 = os.environ.get("PNO_RECIPE") in ("2", "3")
# pno3(12-24): pno2도 모노·가운데 피아노(카레: 좌우 상관 1.0)를 보컬처럼 버린다(C 피아노 단독 입력에서 남긴 양 -17dB,
# 크기를 바꿔도 같음). 겟세마네 피아노도 모노로 바꾸면 -4~-11dB. 학습 피아노가 거의 늘 넓은 스테레오라 '넓으면 피아노'라는
# 지름길을 배운 것 → 피아노 목표만 모노(가운데·한쪽)나 아주 좁게 만들어 섞는다(반주·보컬은 그대로). PNO_RECIPE=3(2를 포함).
PNO3 = os.environ.get("PNO_RECIPE") == "3"
NARROW_P = 0.45
PP = F.ENGINE / "out" / "data" / "poppiano_npy"
if PNO2:
    GTR_CONF_P = 0.35


def is_target(task, s):
    p, c = s["program"], s["inst_class"]
    if task == "piano":
        return p in PIANO_PROGRAMS
    if task == "guitar":
        return c == "Guitar"
    if task == "strings":
        return p in SD.STR_PROGRAMS
    raise ValueError(task)


def is_skip(task, s):
    p = s["program"]
    if task == "piano":
        return p in KEYS_SKIP
    return p in SYNTH_STR_SKIP


def amp_sim(x, rng, dist=False):
    """다이렉트 기타 신호 → 간단한 앰프 흉내(우리가 짠 것, 외부 앰프 모델·IR 안 씀): 하이패스 → 드라이브(tanh) → 캐비닛 EQ."""
    from scipy.signal import butter, sosfilt
    x = sosfilt(butter(2, rng.uniform(80, 200), "highpass", fs=SR, output="sos"), x, axis=-1)
    x = x / (np.abs(x).max() + 1e-6)
    r = rng.random()
    if dist:
        r = rng.uniform(0.45, 1.0)  # 리드: 크런치~하이게인만
    if r < 0.35:
        y = x  # 클린
    else:
        drive = 10 ** (rng.uniform(0.3, 1.8) if r < 0.7 else rng.uniform(1.5, 2.6))  # 크런치 / 디스토션
        bias = rng.uniform(0, 0.2)
        y = np.tanh(drive * x + bias) - np.tanh(bias)
    y = sosfilt(butter(2, rng.uniform(2500, 6500), "lowpass", fs=SR, output="sos"), y, axis=-1)
    y = sosfilt(butter(1, rng.uniform(70, 140), "highpass", fs=SR, output="sos"), y, axis=-1)
    return shelf_eq(y.astype(np.float32), rng)


def _slakh(f, n, rng, st):
    return _fit(F.pan(np.asarray(F.Pool._ld("slakh", f)[st:st + n], np.float32) / 32767, rng), n)


def _nonsilent(fn, tries=6):
    for _ in range(tries):
        x = fn()
        if x is not None and rms(x) > 2e-3:
            return x
    return None


class Pools:
    def __init__(self, split: str, task: str):
        self.split, self.task = split, task
        mo = json.loads((SN / "musopen" / "index.json").read_text(encoding="utf-8"))
        mo = [m for m in mo if m["split"] == split]
        self.quartet = [SN / "musopen" / m["file"] for m in mo if m["kind"] == "strings"]
        self.piano = [SN / "musopen" / m["file"] for m in mo if m["kind"] == "piano"]
        self.pop = []  # 팝 반주 피아노 렌더(pno2)
        if PNO2 and (PP / "index.json").exists():
            self.pop = [PP / f for f in json.loads((PP / "index.json").read_text(encoding="utf-8"))["train" if split == "train" else "val"]]
        p2 = SN / "piano2" / "index.json"
        if p2.exists() and split == "train":
            self.piano += [SN / "piano2" / f for f in json.loads(p2.read_text(encoding="utf-8"))]
        ix = sorted(json.loads((SN / "ensembleset" / "index.json").read_text(encoding="utf-8")), key=lambda t: t["track"])
        val = [t for t in ix if t.get("set") not in (None, "train")] or ix[-8:]
        self.ens = [t for t in ix if t not in val] if split == "train" else val
        sl = json.loads((F.DATA / "slakh" / "index.json").read_text(encoding="utf-8"))
        tracks = sorted(sl)
        tracks = tracks[:-15] if split == "train" else tracks[-15:]
        self.sl = []  # (목표 스템들, 나머지 스템들, 드럼·베이스)
        self.sl_guitar, self.sl_piano, self.sl_tremolo, self.sl_lead = [], [], [], []
        self.sl_gdist = []  # Slakh 오버드라이브·디스토션 기타(리드 톤)
        for t in tracks:
            st = sl[t]["stems"]
            acc = [s for s in st if s["inst_class"] not in NO_ACC and not is_skip(task, s)]
            T = [s["file"] for s in acc if is_target(task, s)]
            O = [s["file"] for s in acc if not is_target(task, s)]
            DB = [s["file"] for s in st if s["inst_class"] in NO_ACC]
            self.sl.append((T, O, DB))
            self.sl_guitar += [s["file"] for s in st if s["inst_class"] == "Guitar"]
            self.sl_gdist += [s["file"] for s in st if s["program"] in ("Overdriven Guitar", "Distortion Guitar")]
            self.sl_piano += [s["file"] for s in st if s["program"] in PIANO_PROGRAMS]
            self.sl_lead += [s["file"] for s in st if s["inst_class"] in ("Synth Lead", "Brass", "Reed", "Pipe", "Organ")]
            self.sl_tremolo += [s["file"] for s in st if s["program"] in ("Tremolo Strings", "String Ensemble 1", "String Ensemble 2", "Violin")]
        self.sl_t = [x for x in self.sl if x[0]]
        self.sl_o = [x for x in self.sl if x[1]]
        self.guitar = {}  # 실연 기타 {세트: [파일]}
        gi = GN / "index.json"
        if gi.exists():
            for e in json.loads(gi.read_text(encoding="utf-8")):
                if e["split"] == split:
                    self.guitar.setdefault(e["set"], []).append(GN / e["file"])
        self.voc = F.Pool(split)

    # ---------- 재료 ----------
    def real_guitar(self, n, rng):
        if not self.guitar:
            return None
        ks = sorted(self.guitar)
        w = np.array([GW.get(k, 0.2) for k in ks])
        k = ks[rng.choice(len(ks), p=w / w.sum())]
        fs = self.guitar[k]
        x = seg(_ld(fs[rng.integers(len(fs))]), n, rng)
        if k == "techs_di" or (k == "techs_mic" and rng.random() < 0.3):
            x = amp_sim(x, rng)
        return x

    def lead_guitar(self, n, rng):
        """gtr2: 일렉 리드·솔로. 실연 다이렉트/단음/마이크를 디스토션 앰프 흉내로, 또는 Slakh 디스토션 기타. 딜레이·잔향 조금."""
        if self.guitar and rng.random() < 0.6:
            ks = [k for k in ("techs_di", "egfx", "techs_mic") if k in self.guitar]
            k = ks[rng.integers(len(ks))]
            fs = self.guitar[k]
            x = _nonsilent(lambda: amp_sim(seg(_ld(fs[rng.integers(len(fs))]), n, rng), rng, dist=True))
        else:
            x = _nonsilent(lambda: self.slakh_one(self.sl_gdist, n, rng))
        if x is None:
            return None
        if rng.random() < 0.5:  # 리드 딜레이
            d = int(rng.uniform(0.18, 0.45) * SR)
            y = x.copy()
            y[:, d:] += x[:, :-d] * np.float32(rng.uniform(0.2, 0.45))
            x = y
        return x.astype(np.float32)

    def slakh_one(self, files, n, rng):
        if not files:
            return None
        f = files[rng.integers(len(files))]
        return _slakh(f, n, rng, int(rng.integers(0, 30 * SR - n)))

    def lead(self, n, rng):
        """리드 보컬: 독창 한 명, 가운데, 마른 소리~약한 잔향."""
        singers = list(self.voc.by_singer)
        v = F.make_voice(self.voc, singers[rng.integers(len(singers))], n, rng)
        v = np.stack([v, v]) / (rms(v) + 1e-6)
        if rng.random() < 0.5:
            v = reverb(v, rng, rng.uniform(0.4, 1.5))
        return v.astype(np.float32)

    # ---------- 목표 ----------
    def target(self, n, rng):
        """-> (목표, 같은 곡의 나머지 또는 None)"""
        r = rng.random()
        if self.task == "piano":
            if PNO2 and self.pop and 0.3 <= r < 0.7:  # pno2: 실연 30% / 팝 반주 렌더 40% / Slakh 30%
                return _nonsilent(lambda: seg(_ld(self.pop[rng.integers(len(self.pop))]), n, rng)), None
            if r < (0.3 if PNO2 and self.pop else 0.55) and self.piano:
                return _nonsilent(lambda: seg(_ld(self.piano[rng.integers(len(self.piano))]), n, rng)), None
        elif self.task == "guitar":
            if GTR2 and rng.random() < LEADGTR_P:
                x = self.lead_guitar(n, rng)
                if x is not None:
                    self._lead = True
                    return x, None
            if r < 0.6 and self.guitar:
                return _nonsilent(lambda: self.real_guitar(n, rng)), None
        elif self.task == "strings":
            S, Oc, _ = self._sp.strings(n, rng)
            return S, Oc
        T, O, _ = self.sl_t[rng.integers(len(self.sl_t))]
        for _ in range(6):
            st = int(rng.integers(0, 30 * SR - n))
            xt = sum(_slakh(f, n, rng, st) * np.float32(10 ** (rng.uniform(-3, 3) / 20)) for f in T)
            if rms(xt) > 2e-3:
                break
        xo = sum(_slakh(f, n, rng, st) * np.float32(10 ** (rng.uniform(-4, 4) / 20)) for f in O) if O and rng.random() < 0.7 else None
        return xt, xo

    # ---------- 혼동 상대(목표 악기 없는 반주) ----------
    def confuser(self, n, rng):
        task = self.task
        r = rng.random()
        if task == "piano":
            if r < GTR_CONF_P:  # 기타(6s 약점: 피아노에 기타 섞임). 12-09 04시: 0.3 → 0.45 (pno1@12000이 Slakh 기타를 -5~-18dB 새게 함)
                return self.real_guitar(n, rng) if (self.guitar and rng.random() < 0.4) else _nonsilent(lambda: self.slakh_one(self.sl_guitar, n, rng))
            if r < GTR_CONF_P + 0.12:
                return seg(_ld(self.quartet[rng.integers(len(self.quartet))]), n, rng)
        elif task == "guitar":
            # 12-09 08시 gtr1@8000 청취 구간 확인: 낡은 침대 0:24(피아노 주인)를 기타로 -2dB 뽑음, 보헤미안 3:09(합창)도 → 피아노 30%로 올림
            if r < 0.15:  # 현악 트레몰로(6s 약점)
                return seg(_ld(self.quartet[rng.integers(len(self.quartet))]), n, rng)
            if r < 0.25:
                return self.slakh_one(self.sl_tremolo, n, rng)
            if r < 0.55:  # 피아노(실연 위주)
                return seg(_ld(self.piano[rng.integers(len(self.piano))]), n, rng) if rng.random() < 0.7 else self.slakh_one(self.sl_piano, n, rng)
            if r < 0.63:  # 리드 악기
                return _nonsilent(lambda: self.slakh_one(self.sl_lead, n, rng))
        elif task == "strings":
            if r < 0.35:  # 피아노 실연(str5와 같은 비중)
                return seg(_ld(self.piano[rng.integers(len(self.piano))]), n, rng)
            if r < 0.45:  # 관악 단독
                return self.slakh_one(self._sp.sl_wind, n, rng)
            if r < 0.55:  # 기타
                return self.real_guitar(n, rng) if (self.guitar and rng.random() < 0.5) else self.slakh_one(self.sl_guitar, n, rng)
            if r < 0.7:  # 리드 악기(신스 리드·금관·목관·오르간): Raise you up 2:04~에서 str5가 가져간 '리드'는 보컬이 아니었다(Kim 보컬 모델로 -80dB)
                return _nonsilent(lambda: self.slakh_one(self.sl_lead, n, rng))
        if r < 0.6 and self.ens:
            t = self.ens[rng.integers(len(self.ens))]
            ss = [s for s in t["stems"] if not (task == "strings" and s["strings"])]
            if ss:
                return seg(_ld(SN / "ensembleset" / ss[rng.integers(len(ss))]["file"]), n, rng)
        _, O, _ = self.sl_o[rng.integers(len(self.sl_o))]
        st = int(rng.integers(0, 30 * SR - n))
        return _fit(sum(_slakh(f, n, rng, st) * np.float32(10 ** (rng.uniform(-4, 4) / 20)) for f in O), n)

    def others(self, n, rng):
        parts = [self.confuser(n, rng) for _ in range(int(rng.integers(1, 4)))]
        parts = [p for p in parts if p is not None and rms(p) > 1e-4]
        if not parts:
            return None
        return sum(p / rms(p) * np.float32(10 ** (rng.uniform(-6, 3) / 20)) for p in parts)


def make_strings6(pools: Pools, n: int, rng):
    """str6: str5 조리법(sdata.make) 그대로 + 리드 보컬·리드 악기·잔향 긴 합창을 '나머지'에 더함.
    근거(12-09): r1 Raise you up 2:04 str5가 가져간 '리드'는 Kim 보컬 모델로 -80dB = 리드 악기로 추정,
    Nella fantasia 2:09 str5 출력 일부는 라이브 합창 잔향."""
    M, S, _ = SD.make(pools._sp, n, rng)
    r = rng.random()
    ref = max(rms(M), 1e-4)
    if r < 0.3:
        V = pools.lead(n, rng)
    elif r < 0.55:
        V = _nonsilent(lambda: pools.slakh_one(pools.sl_lead, n, rng))
    elif r < 0.75:
        V = F.make_choir(pools.voc, n, int(rng.integers(3, 10)), rng)
        if rng.random() < 0.6:
            V = reverb(V, rng, rng.uniform(2.0, 4.0))
    else:
        V = None
    if V is not None and rms(V) > 1e-4:
        M = M + V / rms(V) * np.float32(ref * 10 ** (rng.uniform(-15, 6) / 20))
    g = min(1.0, 0.9 / max(float(np.max(np.abs(M))), 1e-6))
    return (M * g).astype(np.float32), (S * g).astype(np.float32)


def _piano_none(pools: Pools, n: int, rng):
    """gtr2: 피아노가 주인(실연 70%), 그 아래 반주·합창 약간, 기타 없음 → 목표는 0."""
    P = seg(_ld(pools.piano[rng.integers(len(pools.piano))]), n, rng) if rng.random() < 0.7 else _nonsilent(lambda: pools.slakh_one(pools.sl_piano, n, rng))
    if P is None or rms(P) < 1e-4:
        P = seg(_ld(pools.piano[0]), n, rng)
    P = shelf_eq(P, rng)
    P = P / (rms(P) + 1e-6)
    O = pools.others(n, rng) if rng.random() < 0.6 else None
    M = P if O is None or rms(O) < 1e-4 else P + O / rms(O) * np.float32(10 ** (rng.uniform(-18, -3) / 20))
    if rng.random() < 0.4:
        V = F.make_choir(pools.voc, n, int(rng.integers(2, 10)), rng)
        M = M + V / rms(V) * np.float32(10 ** (rng.uniform(-18, 3) / 20))
    if rng.random() < 0.4:
        M = reverb(M, rng, rng.uniform(0.5, 2.0))
    g = rng.uniform(0.3, 0.9) / max(float(np.max(np.abs(M))), 1e-6)
    return (M * g).astype(np.float32), np.zeros_like(M, dtype=np.float32)


def narrow(x, rng):
    """피아노 목표를 모노·좁은 스테레오로(pno3). 절반은 완전 모노 가운데, 1/4은 모노를 한쪽으로, 1/4은 폭 5~40%."""
    m = x.mean(0)
    r = rng.random()
    if r < 0.5:
        y = np.stack([m, m])
    elif r < 0.75:
        th = rng.uniform(0.25, 0.75) * np.pi / 2
        y = np.stack([m * np.cos(th), m * np.sin(th)]) * np.sqrt(2)
    else:
        w = rng.uniform(0.6, 0.95)
        y = (1 - w) * x + w * m[None]
    return y.astype(np.float32)


def make(pools: Pools, n: int, rng):
    """-> mix, target (2, n) float32."""
    if pools.task == "strings":
        return make_strings6(pools, n, rng)
    pools._lead = False
    if GTR2 and pools.task == "guitar" and rng.random() < PNONE_P:
        return _piano_none(pools, n, rng)
    T, Tc = pools.target(n, rng)
    if T is None or rms(T) < 1e-4:
        T = np.zeros((2, n), np.float32)
    O = pools.others(n, rng)
    if Tc is not None and rms(Tc) > 1e-4 and rng.random() < 0.6:
        Tc = Tc / rms(Tc) * np.float32(10 ** (rng.uniform(-6, 3) / 20))
        O = Tc if O is None else O + Tc
    if O is None:
        O = np.zeros_like(T)
    if rms(T) > 1e-6:
        T = shelf_eq(T, rng)
        if rng.random() < 0.5:
            T = reverb(T, rng)
        T = T / rms(T)
        if PNO3 and pools.task == "piano" and rng.random() < NARROW_P:
            T = narrow(T, rng)
            T = T / rms(T)
    if rms(O) > 1e-6:
        O = shelf_eq(O, rng)
        if rng.random() < 0.3:
            O = reverb(O, rng, rng.uniform(0.8, 2.5))
        O = O / rms(O)
    r = rng.random()
    if pools._lead:
        lo, hi = -3, 12  # 솔로: 앞에 크게
    elif r < 0.15:
        lo, hi = -24, -6  # 목표가 작게 깔림
    elif r < 0.3:
        lo, hi = 0, 15  # 목표가 주인
    else:
        lo, hi = -12, 12
    T = T * np.float32(10 ** (rng.uniform(lo, hi) / 20))
    r = rng.random()
    if r < NONE_P:
        T = T * 0  # 목표 없음: 조용해야 한다
    elif r < NONE_P + 0.06 or rms(O) < 1e-6:
        O = O * 0
    ref = max(rms(T), rms(O))
    if rng.random() < CHOIR_P:  # 합창(A2)
        V = F.make_choir(pools.voc, n, int(rng.integers(2, 10)), rng)
        O = O + V / rms(V) * np.float32(ref * 10 ** (rng.uniform(-18, 12) / 20))
    if rng.random() < LEAD_P:  # 리드 보컬(A2, str5 약점)
        V = pools.lead(n, rng)
        O = O + V * np.float32(ref * 10 ** (rng.uniform(-18, 12) / 20))
    if rng.random() < 0.15:  # 드럼·베이스 찌꺼기(htdemucs '그 밖'에 남는 것)
        _, _, DB = pools.sl[rng.integers(len(pools.sl))]
        if DB:
            st = int(rng.integers(0, 30 * SR - n))
            d = _fit(sum(_slakh(f, n, rng, st) for f in DB), n)
            if rms(d) > 1e-4:
                O = O + d / rms(d) * np.float32(ref * 10 ** (rng.uniform(-30, -12) / 20))
    M = T + O
    if rng.random() < 0.3:
        rt = rng.uniform(0.5, 2.0)
        sd = int(rng.integers(1 << 30))
        T = reverb(T, np.random.default_rng(sd), rt)
        O = reverb(O, np.random.default_rng(sd), rt)
        M = T + O
    if rng.random() < 0.1:
        T, M = np.repeat(T.mean(0, keepdims=True), 2, 0), np.repeat(M.mean(0, keepdims=True), 2, 0)
    if rng.random() < 0.5:
        T, M = T[::-1].copy(), M[::-1].copy()
    g = rng.uniform(0.3, 0.9) / max(float(np.max(np.abs(M))), 1e-6)
    return (M * g).astype(np.float32), (T * g).astype(np.float32)


def pools(split, task):
    P = Pools(split, task)
    if task == "strings":
        SD.PIANO_DOM_P, SD.WIND_P, SD.O_REVERB_P = 0.25, 0.25, 0.5
        P._sp = SD.Pools(split)
    return P
