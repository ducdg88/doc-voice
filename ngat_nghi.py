"""Tự ngắt nghỉ khi đọc: nhận diện chỗ cần ngắt trong văn bản (tiếng Việt và tiếng Anh) và cho biết
giây lặng cần chèn ở mỗi chỗ.

Chỗ ngắt (loại, mức vừa):
  phay  dấu phẩy, chấm phẩy, hai chấm            nghe ra khoảng 0,3 giây
  lien  câu dài trên 25 từ không có dấu: ngắt nhẹ trước liên từ (và, nhưng, vì, nên, rồi...;
        "thì", "mà" chỉ khi không có liên từ khác và không đứng ngay sau chủ ngữ ngắn)
  cau   dấu chấm, chấm hỏi, chấm than             nghe ra khoảng 0,6 giây
  lung  dấu ba chấm giữa đoạn                     nghe ra khoảng 0,7 giây
  doan  xuống dòng hay hết đoạn                   nghe ra khoảng 0,9 giây
  cat   chỗ máy buộc cắt câu quá khung đọc (không phải dấu câu)  ngắn nhất

Lặng được chèn bằng cách ghép âm (mảng không hoặc khung mp3 im lặng), không đổi tốc độ đọc.
Công tắc tắt thì trả đúng các giá trị cũ của app (LANG_CU), không đổi gì so với trước.
"""
import re

MUC_NGAT = ("ngan", "vua", "dai")
MUC_NGAT_MAC_DINH = "vua"
TEN_MUC_NGAT = {"ngan": "Ngắn", "vua": "Vừa", "dai": "Dài"}

# giây lặng theo mức
# Giá trị chèn đã trừ phần im sẵn của giọng (đo silencedetect bài mẫu Arthur mức vừa: phẩy 0,32 đến 0,35,
# chấm 0,6 đến 0,65, hết đoạn 0,94 giây).
BANG_LANG = {
    "ngan": {"phay": 0.18, "lien": 0.10, "cau": 0.40, "lung": 0.46, "doan": 0.64, "cat": 0.10},
    "vua":  {"phay": 0.26, "lien": 0.16, "cau": 0.56, "lung": 0.66, "doan": 0.84, "cat": 0.14},
    "dai":  {"phay": 0.36, "lien": 0.22, "cau": 0.74, "lung": 0.84, "doan": 1.08, "cat": 0.18},
}
# giá trị app dùng trước khi có tự ngắt nghỉ (công tắc tắt thì giữ đúng như cũ)
LANG_CU = {"phay": 0.14, "cau": 0.36, "doan": 0.78, "lung": 0.62, "cat": 0.14, "lien": 0.0}

TU_TOI_DA_MENH_DE = 25      # mệnh đề dài hơn số từ này mà không có dấu thì ngắt nhẹ ở liên từ
TU_TOI_THIEU_MENH_DE = 2    # mệnh đề ngắn hơn số từ này (một từ như "Vâng,") thì nối với mệnh đề kế
TU_TOI_THIEU_MOI_BEN = 5    # chỗ ngắt ở liên từ phải chừa ít nhất từng này từ mỗi bên

LIEN_TU_MANH = frozenset((
    "và", "nhưng", "vì", "nên", "rồi", "còn", "hoặc", "nếu", "tuy", "song", "bởi",
    "and", "but", "because", "then", "which", "while", "although", "if", "when"))
# "thì", "mà" hay đứng ngay sau chủ ngữ ("chị ấy thì ở nhà"): chỉ ngắt khi không có liên từ mạnh nào,
# và không ngắt khi trong TU_CHU_NGU_NGAN từ trước nó có liên từ (chủ ngữ ngắn vừa mở mệnh đề).
LIEN_TU_YEU = frozenset(("thì", "mà"))
LIEN_TU = LIEN_TU_MANH | LIEN_TU_YEU
TU_CHU_NGU_NGAN = 3

VIET_TAT = frozenset(("mr", "mrs", "ms", "dr", "prof", "st", "jr", "sr", "vs", "e.g", "i.e", "u.s", "u.k",
                      "a.m", "p.m", "fig", "approx", "inc", "ltd", "mt", "no", "etc", "gen", "lt", "sgt",
                      "ths", "ts", "pgs", "gs", "tp", "ptnt"))

_trang_thai = {"bat": False, "muc": MUC_NGAT_MAC_DINH}


def chuan_muc(muc):
    return muc if muc in MUC_NGAT else MUC_NGAT_MAC_DINH


def dat(bat, muc=MUC_NGAT_MAC_DINH):
    """App đặt công tắc và mức theo cài đặt. Chưa đặt (thư viện, dòng lệnh) thì giữ như cũ: tắt."""
    _trang_thai["bat"] = bool(bat)
    _trang_thai["muc"] = chuan_muc(muc)


def dang_bat():
    return _trang_thai["bat"]


def muc_hien_tai():
    return _trang_thai["muc"]


def lang(loai, bat=None, muc=None):
    """Giây lặng sau chỗ ngắt `loai`; "het" và loại lạ là 0."""
    bat = _trang_thai["bat"] if bat is None else bat
    muc = _trang_thai["muc"] if muc is None else chuan_muc(muc)
    bang = BANG_LANG[muc] if bat else LANG_CU
    return bang.get(loai, 0.0)


def doc_cai_dat(cd):
    """(bật, mức) từ cài đặt đã lưu; chưa có khoá thì mặc định bật, mức vừa (không ghi đè file)."""
    return bool(cd.get("ngat_nghi_tu_dong", True)), chuan_muc(cd.get("ngat_nghi_muc"))


# ---------------------------------------------------------------- tách câu, mệnh đề
def _chu_dau_la_thuong(s):
    """Ký tự chữ đầu tiên của s (bỏ ngoặc, nháy) có phải chữ thường không."""
    for ch in s:
        if ch in "\"'“‘([«":
            continue
        return ch.isalpha() and ch.islower()
    return False


_KET_CAU = re.compile(r"([.!?…。！？]+[\"'”’»)\]]*)(\s+)")


def tach_cau(doan):
    """Một đoạn (một dòng) -> [(câu, loai)], loai là cau hoặc lung (kết thúc bằng dấu ba chấm);
    câu cuối của đoạn có loai None. Không tách sau chữ viết tắt (Mr., e.g., TS.) hay chữ cái đứng
    một mình (J. Smith), và không tách khi chữ kế tiếp viết thường."""
    doan = re.sub(r"\s+", " ", doan or "").strip()
    ra, dau = [], 0
    for m in _KET_CAU.finditer(doan):
        truoc = doan[dau:m.end(1)]
        sau = doan[m.end():]
        tu_cuoi = re.sub(r"[^\w.]", "", truoc.split(" ")[-1]).rstrip(".").lower()
        la_viet_tat = (tu_cuoi in VIET_TAT or (len(tu_cuoi) == 1 and tu_cuoi.isalpha())) and m.group(1).startswith(".")
        la_ba_cham = m.group(1).startswith(("…", "..."))
        if la_viet_tat or not sau:
            continue
        if _chu_dau_la_thuong(sau) and not la_ba_cham:
            continue
        ra.append((truoc.strip(), "lung" if _ket_lung(truoc) else "cau"))
        dau = m.end()
    cuoi = doan[dau:].strip()
    if cuoi:
        ra.append((cuoi, None))
    return ra


def _ket_lung(chu):
    return chu.rstrip("\"')]”’» ").endswith(("…", "..."))


def _so_tu(chu):
    return len(chu.split())


def _tu_sach(tu):
    return re.sub(r"^\W+|\W+$", "", tu).lower()


def _cat_o_lien_tu(chu):
    """Cắt mệnh đề dài ở liên từ gần giữa nhất (mỗi bên còn ít nhất TU_TOI_THIEU_MOI_BEN từ), đệ quy."""
    tu = chu.split()
    n = len(tu)
    if n <= TU_TOI_DA_MENH_DE:
        return [chu]
    khoang = [i for i in range(TU_TOI_THIEU_MOI_BEN, n - TU_TOI_THIEU_MOI_BEN + 1) if i < n]
    ung = [i for i in khoang if _tu_sach(tu[i]) in LIEN_TU_MANH]
    if not ung:                                    # phương án cuối: "thì", "mà" không đứng sau chủ ngữ ngắn
        ung = [i for i in khoang if _tu_sach(tu[i]) in LIEN_TU_YEU
               and not any(_tu_sach(t) in LIEN_TU for t in tu[max(0, i - TU_CHU_NGU_NGAN):i])]
    if not ung:
        return [chu]
    i = min(ung, key=lambda k: abs(k - n / 2))
    while i > TU_TOI_THIEU_MOI_BEN and _tu_sach(tu[i - 1]) in LIEN_TU:   # "vì nếu": ngắt trước cả cụm
        i -= 1
    return _cat_o_lien_tu(" ".join(tu[:i])) + _cat_o_lien_tu(" ".join(tu[i:]))


def tach_menh_de(cau):
    """Một câu -> [(mệnh đề, loai)]; loai là phay (sau dấu phẩy, chấm phẩy, hai chấm), lien (trước liên
    từ trong mệnh đề dài), mệnh đề cuối có loai None (do chỗ kết câu quyết định). Mệnh đề dưới
    TU_TOI_THIEU_MENH_DE từ được nối vào mệnh đề kế, không ngắt riêng. Dấu trong số (1,000, 10:30) không
    bị coi là chỗ ngắt vì sau nó không có khoảng trắng."""
    cau = re.sub(r"\s+", " ", cau or "").strip()
    manh = [m for m in re.split(r"(?<=[,;:，；：])\s+", cau) if m.strip()]
    gop = []
    mang = ""
    for mi, m in enumerate(manh):
        m = f"{mang} {m}".strip() if mang else m
        mang = ""
        if _so_tu(m) < TU_TOI_THIEU_MENH_DE and mi < len(manh) - 1:
            mang = m
            continue
        gop.append(m)
    if mang:                                       # còn sót ở cuối: nối vào mệnh đề trước
        if gop:
            gop[-1] = f"{gop[-1]} {mang}"
        else:
            gop.append(mang)
    ra = []
    for gi, m in enumerate(gop):
        phan = _cat_o_lien_tu(m)
        for pi, p in enumerate(phan):
            if pi < len(phan) - 1:
                loai = "lien"
            elif gi < len(gop) - 1:
                loai = "phay"
            else:
                loai = None
            ra.append((p, loai))
    return ra


def chen_phay_lien_tu(van_ban):
    """Giọng Edge tự ngắt ở dấu câu nhưng không ngắt ở liên từ trong câu dài không dấu: chèn dấu phẩy ở chỗ
    ngắt kiểu lien (Edge nghỉ khoảng 0,3 giây ở dấu phẩy). Mỗi dòng giữ một dòng; chữ không đổi, chỉ thêm phẩy."""
    dong_ra = []
    for dong in (van_ban or "").split("\n"):
        if not re.search(r"\w", dong):
            dong_ra.append(dong)
            continue
        phan = []
        for chu, loai in tach_ngat(dong):
            phan.append(chu + "," if loai == "lien" and not chu.rstrip().endswith((",", ";", ":", ".", "!", "?", "…")) else chu)
        dong_ra.append(" ".join(phan))
    return "\n".join(dong_ra)


def tach_ngat(van_ban):
    """Văn bản -> [(chu, loai)] theo thứ tự đọc. loai là chỗ ngắt SAU chu: phay, lien, cau, lung, doan;
    chu cuối cùng của cả văn bản có loai het. Đoạn tách bởi xuống dòng; mỗi đoạn có chữ mới tính."""
    ra = []
    doan_van = [d.strip() for d in re.split(r"\n", van_ban or "") if re.search(r"\w", d)]
    for di, doan in enumerate(doan_van):
        cac_cau = tach_cau(doan)
        for ci, (cau, ket) in enumerate(cac_cau):
            cuoi_doan = ci == len(cac_cau) - 1
            menh = tach_menh_de(cau)
            for mi, (m, loai) in enumerate(menh):
                if mi < len(menh) - 1:
                    ra.append((m, loai))
                elif cuoi_doan:
                    ra.append((m, "doan"))
                else:
                    ra.append((m, ket or "cau"))
    if ra:
        ra[-1] = (ra[-1][0], "het")
    return ra
