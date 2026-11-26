"""Kiểm thử mô-đun tự nhận diện và tự ngắt nghỉ khi đọc."""
import unittest
import numpy as np
import ngat_nghi
import giong_clone as gc
import doc_voice as dv
import do_ngat_nghi


class KiemTraNgatNghi(unittest.TestCase):
    def setUp(self):
        self._cu = (ngat_nghi.dang_bat(), ngat_nghi.muc_hien_tai())

    def tearDown(self):
        ngat_nghi.dat(*self._cu)

    def test_mac_dinh_cai_dat_bat_va_muc_vua(self):
        bat, muc = ngat_nghi.doc_cai_dat({})
        self.assertTrue(bat)
        self.assertEqual(muc, "vua")
        bat2, muc2 = ngat_nghi.doc_cai_dat({"ngat_nghi_tu_dong": False, "ngat_nghi_muc": "dai"})
        self.assertFalse(bat2)
        self.assertEqual(muc2, "dai")
        bat3, muc3 = ngat_nghi.doc_cai_dat({"ngat_nghi_muc": "khong_hop_le"})
        self.assertEqual(muc3, "vua")

    def test_bang_lang_theo_3_muc_va_khi_tat(self):
        # Mức vừa: phẩy 0.25-0.35s, chấm 0.5-0.7s, đoạn 0.8-1.0s
        self.assertTrue(0.25 <= ngat_nghi.lang("phay", bat=True, muc="vua") <= 0.35)
        self.assertTrue(0.50 <= ngat_nghi.lang("cau", bat=True, muc="vua") <= 0.70)
        self.assertTrue(0.80 <= ngat_nghi.lang("doan", bat=True, muc="vua") <= 1.00)
        self.assertGreater(ngat_nghi.lang("lien", bat=True, muc="vua"), 0.10)

        # Thứ tự ngắn < vừa < dài
        for loai in ("phay", "lien", "cau", "lung", "doan"):
            ngan = ngat_nghi.lang(loai, bat=True, muc="ngan")
            vua = ngat_nghi.lang(loai, bat=True, muc="vua")
            dai = ngat_nghi.lang(loai, bat=True, muc="dai")
            self.assertLess(ngan, vua, f"loai={loai}")
            self.assertLess(vua, dai, f"loai={loai}")

        # Khi tắt trả đúng LANG_CU
        self.assertEqual(ngat_nghi.lang("phay", bat=False), ngat_nghi.LANG_CU["phay"])
        self.assertEqual(ngat_nghi.lang("cau", bat=False), ngat_nghi.LANG_CU["cau"])
        self.assertEqual(ngat_nghi.lang("lien", bat=False), 0.0)
        self.assertEqual(ngat_nghi.lang("het", bat=True, muc="vua"), 0.0)

    def test_tach_cau_dau_cham_hoi_than_ba_cham_va_viet_tat(self):
        doan = "Mr. Smith đến lúc 8 a.m. hôm nay. Anh ấy hỏi: khoẻ không? Tuyệt vời! Còn bạn... sao rồi."
        kq = ngat_nghi.tach_cau(doan)
        self.assertEqual(len(kq), 5)
        self.assertEqual(kq[0], ("Mr. Smith đến lúc 8 a.m. hôm nay.", "cau"))
        self.assertEqual(kq[1], ("Anh ấy hỏi: khoẻ không?", "cau"))
        self.assertEqual(kq[2], ("Tuyệt vời!", "cau"))
        self.assertEqual(kq[3], ("Còn bạn...", "lung"))
        self.assertEqual(kq[4], ("sao rồi.", None))

    def test_tach_menh_de_dau_phay_cham_phay_hai_cham_va_so(self):
        cau = "Vâng, hôm nay trời đẹp, nắng vàng; gió nhẹ: lúc 10:30 có 1,500 người tham dự."
        menh = ngat_nghi.tach_menh_de(cau)
        # "Vâng," chỉ 1 từ nên nối vào mệnh đề kế; 10:30 và 1,500 không bị cắt
        chu_list = [m[0] for m in menh]
        loai_list = [m[1] for m in menh]
        self.assertTrue(chu_list[0].startswith("Vâng, hôm nay"))
        self.assertEqual(loai_list[:-1], ["phay", "phay", "phay"])
        self.assertIsNone(loai_list[-1])
        self.assertIn("10:30", chu_list[-1])
        self.assertIn("1,500", chu_list[-1])

    def test_tach_menh_de_cau_dai_tren_25_tu_ngat_o_lien_tu(self):
        # Câu 30 từ không có dấu phẩy, có liên từ "nhưng" ở giữa
        cau_vi = (
            "Chúng tôi đã chuẩn bị toàn bộ kế hoạch chi tiết cho dự án phát triển phần mềm mới trong suốt ba tháng qua "
            "nhưng kết quả thử nghiệm thực tế vẫn cần thêm thời gian đánh giá kỹ lưỡng."
        )
        self.assertGreater(len(cau_vi.split()), 25)
        menh = ngat_nghi.tach_menh_de(cau_vi)
        self.assertGreaterEqual(len(menh), 2)
        self.assertEqual(menh[0][1], "lien")
        self.assertTrue(menh[1][0].lower().startswith("nhưng "))

        # Câu tiếng Anh trên 25 từ có liên từ "because"
        cau_en = (
            "The engineering team worked tirelessly through the entire weekend to complete the new voice synthesis module "
            "because the community had been waiting patiently for natural breathing pauses in long narrations."
        )
        self.assertGreater(len(cau_en.split()), 25)
        menh_en = ngat_nghi.tach_menh_de(cau_en)
        self.assertGreaterEqual(len(menh_en), 2)
        self.assertEqual(menh_en[0][1], "lien")
        self.assertTrue(menh_en[1][0].lower().startswith("because "))

    def test_cau_dai_khong_tach_chu_ngu_khoi_thi(self):
        # Câu 39 từ từng bị cắt trước "thì", Edge đọc "và chị ấy, thì ở nhà" (tách chủ ngữ khỏi vị ngữ)
        cau = ("Anh ấy đi làm từ sáng sớm tới tận chiều muộn mỗi ngày trong tuần và chị ấy thì ở nhà chăm sóc "
               "con cái cùng với ông bà nội ngoại nhưng cả nhà vẫn vui vẻ hạnh phúc.")
        self.assertGreater(len(cau.split()), 25)
        menh = ngat_nghi.tach_menh_de(cau)
        for chu, _ in menh:
            self.assertFalse(ngat_nghi._tu_sach(chu.split()[0]) in ngat_nghi.LIEN_TU_YEU, chu)
        self.assertTrue(any(chu.startswith("và chị ấy thì ở nhà") for chu, _ in menh), menh)
        self.assertEqual(menh[0][1], "lien")
        self.assertNotIn("ấy, thì", ngat_nghi.chen_phay_lien_tu(cau))

    def test_thi_chi_la_phuong_an_cuoi(self):
        # Không có liên từ mạnh, "thì" không đứng sau chủ ngữ ngắn: vẫn ngắt được ở "thì"
        cau = ("Nếu tất cả các bạn học sinh trong lớp đều chăm chỉ làm bài tập về nhà mỗi buổi tối "
               "thì kết quả học tập cuối năm chắc chắn sẽ tốt hơn rất nhiều so với năm học trước đây.")
        self.assertGreater(len(cau.split()), 25)
        menh = ngat_nghi.tach_menh_de(cau)
        self.assertEqual(len(menh), 2, menh)
        self.assertTrue(menh[1][0].startswith("thì kết quả"), menh)

    def test_tach_ngat_nhieu_doan_va_nhieu_cau(self):
        vb = "Câu mở đầu, có dấu phẩy. Câu thứ hai!\nĐoạn mới bắt đầu ở đây."
        kq = ngat_nghi.tach_ngat(vb)
        self.assertEqual(
            kq,
            [
                ("Câu mở đầu,", "phay"),
                ("có dấu phẩy.", "cau"),
                ("Câu thứ hai!", "doan"),
                ("Đoạn mới bắt đầu ở đây.", "het"),
            ],
        )

    def test_tich_hop_giong_clone_va_edge_khong_doi_toc_do(self):
        vb = "Xin chào bạn, hôm nay trời rất đẹp. Chúng ta bắt đầu đọc nhé!\nĐoạn thứ hai tiếp tục."
        ngat_nghi.dat(True, "vua")
        phan_bat = gc.chia_phan_clone(vb)
        ngat_list = [p["ngat"] for p in phan_bat]
        self.assertEqual(ngat_list, ["phay", "cau", "doan", "het"])
        self.assertAlmostEqual(gc.lang_sau("phay"), ngat_nghi.BANG_LANG["vua"]["phay"], places=2)
        self.assertAlmostEqual(gc.lang_sau("cau"), ngat_nghi.BANG_LANG["vua"]["cau"], places=2)
        self.assertAlmostEqual(gc.lang_sau("doan"), ngat_nghi.BANG_LANG["vua"]["doan"], places=2)

        # Ghép phần chèn đúng số mẫu lặng bằng mảng 0, không đổi tốc độ mẫu nói
        sr = 24000
        mau_noi = np.ones(int(0.2 * sr), dtype=np.float32) * 0.2
        ghep, moc = gc.ghep_phan([(mau_noi, gc.lang_sau("phay")), (mau_noi, gc.lang_sau("cau")), (mau_noi, 0.0)], sr)
        mong_doi = len(mau_noi) * 3 + int(round(sr * gc.lang_sau("phay"))) + int(round(sr * gc.lang_sau("cau")))
        self.assertAlmostEqual(len(ghep), mong_doi, delta=10)

        # Đường Edge: Edge tự nghỉ ở dấu câu nên vẫn gửi cả khối, không chèn lặng riêng (chia nhỏ sẽ dài hơn)
        muc_edge = dv.muc_doc_tu_ngat(vb)
        self.assertTrue(all(m[0] == "text" for m in muc_edge))

        # Khi tắt công tắc: quay về hành vi cũ
        ngat_nghi.dat(False, "vua")
        muc_tat = dv.muc_doc_tu_ngat(vb)
        self.assertEqual(muc_tat, [("text", d) for d in dv.chia_doan(vb)])

    @unittest.skipUnless(do_ngat_nghi.tim_ffmpeg(), "cần ffmpeg để đo silencedetect")
    def test_silencedetect_khoa_khoang_lang_clone_5_cau(self):
        """Đúng đường giọng clone (chia_phan_clone, lang_sau, ghep_phan) với tiếng nói giả bằng âm thuần:
        5 câu cho 4 khoảng lặng từ 0,5 giây (câu cuối kết thúc file) khớp từng dấu cuối câu, phẩy trong dải
        0,25 đến 0,35, công tắc tắt thì không còn khoảng lặng từ 0,5 giây nào ngoài các hằng cũ."""
        import tempfile
        sr = 24000

        def dung_va_do(bat):
            ngat_nghi.dat(bat, "vua")
            phan = gc.chia_phan_clone(do_ngat_nghi.DOAN_MAU)
            cac = []
            for p in phan:
                t = np.arange(int(sr * 0.11 * len(p["chu"].split())))
                am = (0.3 * np.sin(2 * np.pi * 220 * t / sr)).astype(np.float32)
                cac.append((am, gc.lang_sau(p["ngat"])))
            ghep, _ = gc.ghep_phan(cac, sr)
            with tempfile.TemporaryDirectory() as tam:
                duong = f"{tam}/mau.wav"
                gc.ghi_wav(duong, ghep, sr)
                return phan, [l[2] for l in do_ngat_nghi.do_lang(duong, -35, 0.2) if l[2] is not None]

        phan, lang = dung_va_do(True)
        dau_cuoi_cau = sum(1 for c in do_ngat_nghi.DOAN_MAU if c in ".!?")
        self.assertEqual(dau_cuoi_cau, do_ngat_nghi.SO_CAU_MAU)
        dai = [x for x in lang if x >= 0.5]
        self.assertEqual(len(dai), dau_cuoi_cau - 1, lang)
        for x in lang:
            if x < 0.5:
                self.assertTrue(0.25 <= x <= 0.35, f"phẩy ngoài dải 0,25 đến 0,35: {x}")
        mong = sorted(gc.lang_sau(p["ngat"]) for p in phan if p["ngat"] in ("cau", "doan"))
        for do, mo in zip(sorted(dai), mong):
            self.assertAlmostEqual(do, mo, delta=0.06)

        _, lang_tat = dung_va_do(False)
        self.assertEqual(len([x for x in lang_tat if x >= 0.5]), 1)       # chỉ chỗ hết đoạn (0,78 giây cũ)

    def test_edge_chen_phay_o_lien_tu_va_giu_nguyen_chu(self):
        cau_dai = ("Chúng tôi đã chuẩn bị toàn bộ kế hoạch chi tiết cho dự án phát triển phần mềm mới trong suốt ba "
                   "tháng qua nhưng kết quả thử nghiệm thực tế vẫn cần thêm thời gian đánh giá kỹ lưỡng.")
        vb = "Câu ngắn thôi.\n" + cau_dai
        ra = ngat_nghi.chen_phay_lien_tu(vb)
        self.assertIn("ba tháng qua, nhưng kết quả", ra)
        self.assertEqual(ra.split("\n")[0], "Câu ngắn thôi.")
        # chỉ thêm dấu phẩy: bỏ phẩy thì chữ y nguyên
        self.assertEqual(ra.replace(",", ""), vb.replace(",", ""))
        ngat_nghi.dat(True, "vua")
        self.assertIn("ba tháng qua, nhưng", " ".join(m[1] for m in dv.muc_doc_tu_ngat(vb)))
        ngat_nghi.dat(False, "vua")
        self.assertNotIn("qua, nhưng", " ".join(m[1] for m in dv.muc_doc_tu_ngat(vb)))


if __name__ == "__main__":
    unittest.main()
