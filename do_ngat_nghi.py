"""Đo tự ngắt nghỉ bằng ffmpeg silencedetect: đọc cùng một đoạn mẫu lúc tắt và lúc bật, in số khoảng lặng
và độ dài từng khoảng, ghi hai file mp3 (trước, sau) để nghe thử.

Chạy:  python do_ngat_nghi.py [thư mục ra] [giọng Edge]
Cần ffmpeg trên máy và mạng cho Edge. Không ghi đè cài đặt đã lưu, chỉ đặt công tắc trong tiến trình này.
"""
import asyncio
import os
import re
import subprocess
import sys

import doc_voice as dv
import ngat_nghi

GIONG_MAC_DINH = "vi-VN-HoaiMyNeural"  # NamMinh hay trả NoAudioReceived với câu ngắn (phía dịch vụ Edge)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

# 5 câu, 2 đoạn: 4 chỗ kết câu có lặng sau nó (câu cuối kết thúc file), 3 dấu phẩy, 1 câu dài trên 25 từ
DOAN_MAU = (
    "Hôm nay trời nắng đẹp, gió nhẹ thổi qua hàng cây. Chúng tôi đã chuẩn bị toàn bộ kế hoạch chi tiết cho "
    "buổi dã ngoại cuối tuần, từ việc đặt xe, mua đồ ăn cho cả nhóm, cho đến việc kiểm tra lại thời tiết nhưng "
    "vẫn mong là trời sẽ không đổ mưa vào buổi chiều. Bạn có muốn đi cùng không?\n"
    "Nếu có thì hãy trả lời sớm nhé! Hẹn gặp lại các bạn."
)
SO_CAU_MAU = 5


def tim_ffmpeg():
    import shutil
    return shutil.which("ffmpeg")


def do_lang(duong, nguong_db=-35, toi_thieu=0.2):
    """Danh sách (bắt_đầu, kết_thúc, dài) giây của các khoảng lặng từ `toi_thieu` giây trở lên."""
    ff = tim_ffmpeg()
    if not ff:
        raise RuntimeError("không thấy ffmpeg")
    kq = subprocess.run([ff, "-hide_banner", "-nostats", "-i", duong, "-af",
                         f"silencedetect=noise={nguong_db}dB:d={toi_thieu}", "-f", "null", "-"],
                        capture_output=True, text=True, creationflags=NO_WINDOW)
    bd = [float(x) for x in re.findall(r"silence_start: ([-\d.e]+)", kq.stderr)]
    kt = [(float(a), float(b)) for a, b in re.findall(r"silence_end: ([-\d.e]+) \| silence_duration: ([-\d.e]+)", kq.stderr)]
    ra = []
    for i, (cuoi, dai) in enumerate(kt):
        ra.append((cuoi - dai, cuoi, dai))
    if len(bd) > len(kt):                              # lặng kéo tới hết file
        ra.append((bd[-1], None, None))
    return ra


def thoi_luong(duong):
    ff = tim_ffmpeg()
    kq = subprocess.run([ff, "-hide_banner", "-i", duong, "-f", "null", "-"], capture_output=True, text=True,
                        creationflags=NO_WINDOW)
    m = re.findall(r"time=(\d+):(\d+):([\d.]+)", kq.stderr)
    if not m:
        return 0.0
    h, p, s = m[-1]
    return int(h) * 3600 + int(p) * 60 + float(s)


def tong_hop(van_ban, giong=GIONG_MAC_DINH):
    """Đúng đường app dùng: muc_doc_tu_ngat -> mỗi chữ một lượt Edge, mỗi lặng một mảng mp3 im."""
    muc = dv.muc_doc_tu_ngat(van_ban)

    async def tat_ca():
        ra = []
        for m in muc:                                  # tuần tự và giãn nhịp: Edge hay trả NoAudioReceived khi dồn
            if m[0] == "pause":
                ra.append(dv.tao_khoang_lang_mp3(m[1]))
                continue
            for lan in range(4):
                try:
                    ra.append((await dv.tao_doan(m[1], giong, "+0%", "+0Hz"))[0])
                    break
                except Exception:
                    if lan == 3:
                        raise
                    await asyncio.sleep(3 * (lan + 1))
            await asyncio.sleep(0.6)
        return ra
    return b"".join(asyncio.run(tat_ca())), muc


def chay(thu_muc_ra, giong=GIONG_MAC_DINH):
    os.makedirs(thu_muc_ra, exist_ok=True)
    ket = {}
    for ten, bat in (("truoc-tat", False), ("sau-bat-vua", True)):
        ngat_nghi.dat(bat, "vua")
        mp3, muc = tong_hop(DOAN_MAU, giong)
        duong = os.path.join(thu_muc_ra, f"{ten}.mp3")
        with open(duong, "wb") as f:
            f.write(mp3)
        ket[ten] = {"file": duong, "giay": thoi_luong(duong), "lang": do_lang(duong), "muc": muc}
    ngat_nghi.dat(False)
    return ket


def chay_clone(thu_muc_ra, tam, slug="arthur"):
    """Giọng clone (Arthur, máy đọc Nhẹ) lúc tắt và lúc bật mức vừa; mỗi lượt một thư mục việc riêng."""
    import giong_clone as gc
    import may_nhe as mn
    os.makedirs(thu_muc_ra, exist_ok=True)
    may = mn.MayDocNhe()
    ket = {}
    for ten, bat in (("arthur-truoc-tat", False), ("arthur-sau-bat-vua", True)):
        ngat_nghi.dat(bat, "vua")
        doc = gc.DocDaiClone(os.path.join(tam, ten), may, None)
        duong = os.path.join(thu_muc_ra, f"{ten}.mp3")
        doc.chay(DOAN_MAU, slug, gc.MUC_MAC_DINH, duong)
        ket[ten] = {"file": duong, "giay": thoi_luong(duong), "lang": do_lang(duong), "muc": []}
    ngat_nghi.dat(False)
    return ket


def in_ket_qua(ket):
    for ten, k in ket.items():
        dai = [x for x in k["lang"] if x[2] is not None]
        dai_cau = [x for x in dai if x[2] >= 0.5]
        print(f"{ten}: {k['giay']:.2f} giây, {len(dai)} khoảng lặng từ 0,2 giây, "
              f"{len(dai_cau)} khoảng từ 0,5 giây (kết câu, hết đoạn)")
        for bd, kt, d in dai:
            print(f"   {bd:7.2f} -> {kt:7.2f}  dài {d:.2f}")


if __name__ == "__main__":
    ra = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "ngat-nghi-do")
    if len(sys.argv) > 2 and sys.argv[2] == "clone":     # python do_ngat_nghi.py <ra> clone <thư mục tạm>
        import tempfile
        in_ket_qua(chay_clone(ra, sys.argv[3] if len(sys.argv) > 3 else tempfile.mkdtemp()))
    else:
        in_ket_qua(chay(ra, sys.argv[2] if len(sys.argv) > 2 else GIONG_MAC_DINH))

