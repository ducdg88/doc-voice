"""Kiểm thử mô-đun tự nhận diện và tự ngắt nghỉ khi đọc (NV-2053)."""
import unittest
import numpy as np
import ngat_nghi
import giong_clone as gc
import doc_voice as dv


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
        self.assertAlmostEqual(gc.lang_sau("phay"), 0.30, places=2)
        self.assertAlmostEqual(gc.lang_sau("cau"), 0.60, places=2)
        self.assertAlmostEqual(gc.lang_sau("doan"), 0.90, places=2)

        # Ghép phần chèn đúng số mẫu lặng bằng mảng 0, không đổi tốc độ mẫu nói
        sr = 24000
        mau_noi = np.ones(int(0.2 * sr), dtype=np.float32) * 0.2
        ghep, moc = gc.ghep_phan([(mau_noi, gc.lang_sau("phay")), (mau_noi, gc.lang_sau("cau")), (mau_noi, 0.0)], sr)
        mong_doi = len(mau_noi) * 3 + int(round(sr * 0.30)) + int(round(sr * 0.60))
        self.assertAlmostEqual(len(ghep), mong_doi, delta=10)

        # Đường Edge sinh mục ("text", ...) và ("pause", ...)
        muc_edge = dv.muc_doc_tu_ngat(vb)
        loai_edge = [m[0] for m in muc_edge]
        self.assertIn("pause", loai_edge)
        self.assertEqual(muc_edge[-1][0], "text")

        # Khi tắt công tắc: quay về hành vi cũ
        ngat_nghi.dat(False, "vua")
        muc_tat = dv.muc_doc_tu_ngat(vb)
        self.assertTrue(all(m[0] == "text" for m in muc_tat))


if __name__ == "__main__":
    unittest.main()
