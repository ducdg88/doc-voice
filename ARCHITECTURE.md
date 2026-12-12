# ARCHITECTURE / Kiến trúc: Đọc Voice (doc-voice)

Tiếng Việt kèm English ở các mục chính.

## 1. Dự án là gì / What it is
- App Windows (Tkinter, đóng gói PyInstaller thành `DocVoice.exe`) chuyển văn bản thành giọng nói, xuất mp3 và srt cho người làm video.
- Windows desktop app (Tkinter, packaged with PyInstaller as `DocVoice.exe`) that turns text into speech and exports mp3 + srt for video makers.
- Hai đường sinh giọng / Two voice paths:
  - **Giọng Edge**: Microsoft Edge Neural qua `edge_tts`, cần mạng, không cần khoá. / Edge neural voices, network required, no API key.
  - **Giọng clone trên máy / On-device clone voice**: giọng **Arthur có sẵn trong app** (chỉ nhúng dấu giọng 1 KB, không kèm mẫu âm thanh) và các giọng do người dùng nhập bằng gói `.dgvoice`. Hai máy đọc / two engines (Arthur chỉ chạy máy Nhẹ / Arthur runs on Light only):
    - **Nhẹ (Light, mọi máy / any PC)**, mặc định: Edge TTS tạo giọng nguồn rồi đổi chất giọng bằng OpenVoice V2 tone color converter chạy onnxruntime trên CPU (`may_nhe.py`, `may_nhe_onnx/`). Không cần GPU. Lần đầu tự tải thêm khoảng 254 MB (model 131 MB từ Hugging Face và công cụ âm thanh), kiểm sha256.
    - **Chuẩn cao (High quality, GPU NVIDIA)**: máy đọc VoxCPM2 chạy cục bộ qua HTTP `127.0.0.1`, dùng nếu máy có sẵn.
  - **Đọc đa ngôn ngữ / Multi-language clone reading**: giọng clone đọc được mọi ngôn ngữ (Tây Ban Nha, Pháp, Đức, Nhật...). Máy Nhẹ cho Edge đọc text bằng **giọng nguồn bản địa** của ngôn ngữ đó (ví dụ `es-ES-AlvaroNeural` cho tiếng Tây Ban Nha) rồi OpenVoice mới đổi chất giọng sang giọng clone, nên phát âm chuẩn ngôn ngữ đó. Ngôn ngữ đọc = locale đang chọn ở ô Ngôn ngữ; ở nhóm ★ Giọng clone thì theo `locale` trong `voice.json` của chính giọng. Chuẩn hoá chữ và kiểm whisper chạy đúng ngôn ngữ (số không bị đổi thành chữ tiếng Anh; tiếng Anh giữ nguyên bộ chuẩn hoá cũ). Giọng nguồn Edge lấy từ danh sách sống (giọng Male neural của locale), rồi map cố định `may_nhe.GIONG_NGUON_THEO_NGON_NGU`, rồi Christopher. / Clone voices read any language: Edge reads with a native source voice, then OpenVoice recolors to the clone timbre; normalization and the whisper check run in that language.
  - **Nghe ngay / Instant play**: bấm Nghe hoặc Đọc kịch bản YouTube là phát câu đầu sau khoảng 3 giây, phần sau sinh tiếp trong lúc phát (`phat_luong.py`).
  - **Gói giọng `.dgvoice`**: Xuất giọng, Nhập giọng để chia sẻ giọng giữa những người có quyền dùng giọng đó. / Export and import voice packs between people who hold the rights to that voice.
- Chạy từ mã / Run from source: `python doc_voice.py`. Đóng gói / Build: `powershell -NoProfile -ExecutionPolicy Bypass -File dong-goi.ps1 -ArthurNhung` ra `dist\arthur\DocVoice.exe`.
- Test (cổng của `phat-hanh.ps1`, cả bộ trong một tiến trình, tuần tự / whole suite, one process, sequential): `.venv\Scripts\python.exe -X utf8 -m unittest kiem_tra_doc_voice`. Không chạy song song (không `-n`, không xdist).
- Kiểm mã / Lint (giống CI `kiem`, PowerShell): `python -m pyflakes (git ls-files '*.py')` và `python -W error::SyntaxWarning -m compileall -q (git ls-files '*.py')`, cả hai mã 0. Lớp test `KiemTraMaSachCongKhai` chạy cùng bước đó và quét chữ nội bộ trong mọi file của kho. / Lint every tracked .py file; the same check runs inside the test suite.
- App không mở cổng. Máy đọc GPU (nếu có) nghe ở `127.0.0.1`. / The app opens no port.

## 2. Sơ đồ kiến trúc / Architecture diagram

```mermaid
flowchart LR
  ND[Người dùng / User] --> APP[doc_voice.py App Tkinter]
  APP -->|giọng Edge| CD[chia_doan]
  CD --> EDGE[(Microsoft Edge TTS)]
  EDGE --> SRTE[tao_srt]
  APP -->|giọng clone + mức cảm xúc| CHIA[giong_clone.chia_phan_clone + chuan_hoa_tieng_anh]
  CLI[giong_clone.py main] --> CHIA
  CHIA --> DD[DocDaiClone]
  DD -->|máy Chuẩn cao| VOX[(Máy đọc VoxCPM2 cục bộ, GPU)]
  DD -->|máy Nhẹ| MN[may_nhe.MayDocNhe CPU]
  MN -->|giọng nguồn| EDGE
  MN -->|onnxruntime| OX[may_nhe_onnx OpenVoice V2]
  MN -->|tải lần đầu, kiểm sha256| HF[(Hugging Face OpenVoiceV2, ffmpeg)]
  DD -->|phần đã sinh| PL[phat_luong.PhatLuong waveOut]
  APP -->|Nghe, Tạm dừng, Tiếp, bấm đúp câu| PL
  APP <-->|Xuất giọng, Nhập giọng| GOI[(Gói giọng .dgvoice)]
  DD -->|wav từng phần| KD[KiemDoc faster-whisper CPU]
  DD <-->|phan_xxxxx.wav, so_viec.json| TAM[(clone_tam)]
  DD --> GHEP[cat_lang + ghep_phan]
  GHEP --> HK[hau_ky ffmpeg: khử ồn, de-esser, loudnorm -14 LUFS]
  GHEP --> SRTC[tao_srt_clone 42 ký tự x 2 dòng]
  HK --> RA[(mp3 320k 48 kHz, wav tuỳ chọn)]
  SRTC --> RA
  SRTE --> RA
  APP -->|dịch| GT[(Google Translate endpoint)]
  CI[(CI kiem, GitHub Actions)] -->|compileall, pyflakes mọi file .py, cả bộ test| APP
```

## 3. Quy trình chạy chính / Main flow

Giọng clone / Clone voice:
1. Người dùng chọn ngôn ngữ giọng clone, giọng đã nhập, mức cảm xúc (Tự động theo kịch bản, Trung tính, Kể chuyện, Hào hứng), dán văn bản, bấm Chuyển đổi.
2. `chia_phan_clone` chia đoạn, câu; câu dài cắt ở dấu phẩy gần giữa.
3. Mỗi phần: áp từ điển cách đọc, `chuan_hoa_tieng_anh` (số, năm, %, $, đơn vị, viết tắt), thêm tiền tố cảm xúc, gửi tới máy đọc.
4. `KiemDoc` nghe lại bằng faster-whisper (CPU), tính WER; lệch thì sinh lại tối đa 3 lần, giữ bản tốt nhất.
5. Mỗi phần xong ghi ngay vào `clone_tam/<mã việc>`; bấm Dừng thì dừng sau câu đang đọc, chạy lại thì bỏ qua phần đã có.
6. `cat_lang`, `lam_mem_mep`, `ghep_phan` ghép các phần, chèn lặng giữa câu và giữa đoạn.
7. `hau_ky` (ffmpeg): lọc tiếng ồn thấp, khử ồn nhẹ, de-esser, loudnorm 2 lượt (I=-14, TP=-1.5), ra mp3 320 kbps 48 kHz.
8. `tao_srt_clone` tạo srt từ mốc thời gian thật: tối đa 2 dòng x 42 ký tự.

Tự ngắt nghỉ / Auto pauses (`ngat_nghi.py`): mặc định bật, mức vừa. `tach_menh_de` tách mỗi câu thành mệnh đề ở phẩy, chấm phẩy, hai chấm (dấu trong số như 1,500 hay 10:30 không tách; mệnh đề dưới 2 từ nối vào mệnh đề kế) và ngắt nhẹ ở liên từ khi mệnh đề dài trên 25 từ không có dấu; `chia_phan_clone` gắn loại chỗ ngắt vào từng phần (`phay`, `lien`, `cau`, `lung`, `doan`, `cat`), `lang_sau` đổi loại thành giây lặng theo mức ngắn, vừa, dài, `ghep_phan` chèn mảng im, không đổi tốc độ đọc. Tắt công tắc thì trả đúng các hằng cũ (`LANG_CU`). Mức vừa đo bằng ffmpeg `silencedetect` trên bài mẫu 5 câu của Arthur: tắt 1 khoảng lặng từ 0,5 giây, bật 4 khoảng (khớp 5 dấu cuối câu, câu cuối kết thúc file); phẩy 0,32 đến 0,34 giây, chấm 0,64 đến 0,65 giây, hết đoạn 0,94 giây. Giọng Edge: Edge tự nghỉ ở dấu câu (đo: phẩy 0,32 giây, chấm 0,95 giây) và tự thêm 1,05 giây im mỗi lượt gửi, nên không chia nhỏ; chỉ chèn dấu phẩy ở liên từ trong câu dài (`chen_phay_lien_tu`), mức ngắn, vừa, dài không đổi được chỗ nghỉ của Edge. / Auto pauses are on by default (medium): clauses are split at commas, semicolons, colons and, in clauses over 25 words, at conjunctions; silence is inserted by stitching, never by changing speech speed. With the switch off the old values apply. For Edge voices the service already pauses at punctuation and pads every request with 1.05 s of silence, so only a comma is added before conjunctions in long sentences.

English: pick a clone voice and emotion level, paste text, press Convert. Text is split into sentences, normalised, synthesised, re-checked with a local speech recogniser (WER), stitched with natural pauses, mastered to -14 LUFS, and exported as mp3 plus srt.

Nghe ngay / Instant play: `tach_chuong` lọc ghi chú và lấy tiêu đề làm chapters; `DocDaiClone.chay` sinh trước câu đang nghe; `PhatLuong` phát qua waveOut, có đệm thích ứng khi máy bận; sinh đủ thì xuất file ngay.

Giọng Edge / Edge voices: chia đoạn 2.500 ký tự, gửi song song `edge_tts`, ghép mp3, srt theo SentenceBoundary.

Phát hành và cập nhật / Release and update: chi tiết trong `docs/PHAT-HANH.md`. Bản đăng công khai luôn là bản Arthur nhúng dấu giọng (`-ArthurNhung`), không kèm mẫu âm thanh; `quet-ban-team.ps1` quét chặn. Tự cập nhật chỉ thay file exe, không đè cài đặt của người dùng ở `%APPDATA%\DocVoice`.

## 4. Bảng thành phần / Components
| Tên / Name | File | Việc / Role |
|---|---|---|
| App | `doc_voice.py` | Giao diện, chọn giọng, cảm xúc, điều phối Edge hoặc clone, cài đặt, tự cập nhật / UI and orchestration |
| Giọng clone | `giong_clone.py` | Chuẩn hoá tiếng Anh, chia phần, gọi máy đọc, kiểm whisper, ghép, hậu kỳ, srt, dòng lệnh / Clone pipeline and CLI |
| Máy đọc nhẹ | `may_nhe.py`, `may_nhe_onnx/` | Edge + OpenVoice V2 ONNX trên CPU / CPU engine |
| Phát luồng | `phat_luong.py` | waveOut qua ctypes, phát trong lúc sinh, tạm dừng, nhảy câu, đệm thích ứng / Streaming playback |
| Kiểm chất lượng | `kiem_chat_luong.py`, `cai-kiem-sau.ps1` | Chấm ĐẠT hoặc KHÔNG ĐẠT từng bản đọc: mất tiếng, im bất thường, lặp, thiếu từ, click chỗ ghép, sai giọng từng câu; tự đọc lại phần lỗi; báo cáo json và html; nút Chạy nhiều kịch bản. `cai-kiem-sau.ps1` cài tầng nghe lại (faster-whisper) / Quality check per take |
| Tự ngắt nghỉ | `ngat_nghi.py`, `do_ngat_nghi.py`, `test_ngat_nghi.py` | Nhận diện chỗ ngắt (dấu câu, xuống dòng, liên từ trong câu dài), bảng giây lặng 3 mức, công tắc; `do_ngat_nghi.py` đọc cùng một bài mẫu lúc tắt và lúc bật rồi đo bằng ffmpeg `silencedetect` (`python do_ngat_nghi.py <thư mục ra> clone` cho Arthur, bỏ `clone` cho Edge); test khoá số khoảng lặng và dải giây / Auto pause detection, 3 levels, switch, silencedetect measurement |
| Kiểm kịch bản | `kich_ban_kiem.py` | Trước khi đọc: báo câu quá dài, ký hiệu lạ, số điện thoại, ngày, giờ, viết tắt dễ đọc sai và gợi ý sửa / Script pre-check |
| Máy đọc GPU riêng | `may_doc_clone.py` | Chế độ Chuẩn cao (VoxCPM2 trên GPU NVIDIA) khi máy có sẵn môi trường; bản phát hành dùng chế độ Nhẹ / Optional GPU engine |
| Test | `kiem_tra_doc_voice.py` | Test hàm chuẩn hoá, giọng clone, gói giọng, máy nhẹ, nghe luồng, tự cập nhật. Mọi `App` trong test mở qua `mo_app_an()` (giữ bộ thông dịch Tcl tới khi tiến trình thoát, dọn ở luồng chính); lớp `KiemTraTkChiHuyOLuongChinh` khoá điều này. `KiemTraMaSachCongKhai`: pyflakes, biên dịch không cảnh báo, không chữ nội bộ trong kho; `KiemTraDuongMayKhongGhiCung`: thư mục Studio và python VoxCPM không ghi cứng / Tests; every test App goes through `mo_app_an()` |
| CI | `.github/workflows/kiem.yml` | Mỗi push, pull request: compileall (SyntaxWarning là lỗi) và pyflakes trên mọi file .py, rồi cả bộ test / Lint and tests on every push |
| Đóng gói | `dong-goi.ps1`, `requirements.txt` | PyInstaller onefile; `-ArthurNhung` ra bản phát hành và quét chặn / Packaging |
| Quét bản phát hành | `quet-ban-team.ps1` | Chặn mẫu giọng lọt vào bản đăng công khai / Release safety scan |
| Phát hành | `phat-hanh.ps1`, `docs/PHAT-HANH.md`, `docs/RELEASE-v*.md` | Quy trình phát hành một lệnh, ghi chú song ngữ / Release flow |
| Bộ cập nhật bản cũ | `docs/cap-nhat-cu/` | Hàm tự cập nhật của bản cũ, dùng cho test mô phỏng / Old updater snapshots for tests |

## 5. Dữ liệu và tích hợp / Data and integrations
- Cài đặt / Settings: `cai_dat.json` (chạy mã: thư mục app; exe: `%APPDATA%\DocVoice`). Khoá tự ngắt nghỉ `ngat_nghi_tu_dong` (bật hay tắt) và `ngat_nghi_muc` (`ngan`, `vua`, `dai`) chỉ được ghi khi người dùng bấm Lưu trong hộp Cài đặt; chưa có khoá thì mặc định bật, mức vừa, không ghi đè file.
- Thư mục tạm clone: `%APPDATA%\DocVoice\clone_tam\<mã việc>\`; có thể xoá khi không cần chạy tiếp.
- Model máy Nhẹ / Light engine model: `%LOCALAPPDATA%\DocVoice\may_nhe\` (OpenVoice V2, MIT, Hugging Face), ffmpeg LGPL ghim đúng một bản, kiểm sha256.
- Giọng Arthur (giọng mặc định đi kèm app): dấu giọng 1 KB `giong_nhung/arthur/se.npy` nằm trong kho (từ 1.6.0) và trong exe, không thể khôi phục âm thanh từ đó; mẫu âm thanh không đưa lên. / Arthur (default voice shipped with the app): a 1 KB voice fingerprint in the repo (since 1.6.0) and inside the exe; no audio can be recovered from it.
- Giọng người dùng nhập / Imported voices: `%APPDATA%\DocVoice\giong_clone\<tên>\`, gói phải ghi rõ quyền sử dụng.
- Tích hợp / Integrations: Edge TTS, Google Translate endpoint, Hugging Face (tải model), ffmpeg, faster-whisper (tuỳ chọn).
- Chế độ Chuẩn cao (GPU, tuỳ chọn) và tầng nặng của kiểm chất lượng không ghi cứng đường dẫn máy nào / The optional GPU engine and the heavy quality check hard-code no machine path:
  - Thư mục DG Voice Studio: Cài đặt, rồi biến `DOCVOICE_STUDIO`, rồi tự tìm thư mục `DG Voice Studio` có `voice_daemon.py` ở gốc các ổ cố định (`thu_muc_studio_mac_dinh()`).
  - Python của VoxCPM (`python_voxcpm()`): khoá `voxcpm_python` trong `config.json` của DG Voice Studio, rồi biến `DOCVOICE_VOXCPM_PYTHON`; không đặt hay đặt sai đường thì tự tìm: python mà Studio tự ghi trong lệnh chạy ở đầu `voice_daemon.py`, venv trong thư mục Studio hay `dg_root`, rồi venv `.venv-voxcpm`, `.venv`, `venv` sâu một tầng ở gốc các ổ cố định (`venv_tren_o()`, chỉ kiểm tồn tại, nhớ cả phiên). Chỉ nhận venv có gói `voxcpm`. Model theo khoá `dg_root`. Không tìm ra thì báo rõ cách đặt, chế độ Nhẹ vẫn chạy.
  - Python tầng nặng kiểm chất lượng (faster-whisper, resemblyzer, `tim_python_nang()`): khoá `python_kiem` trong `cai_dat.json` (do `cai-kiem-sau.ps1` ghi, hộp Cài đặt không có ô này), rồi biến `DOCVOICE_PYTHON_KIEM`, rồi venv kiểm sâu có sẵn trên máy (`%LOCALAPPDATA%\DocVoice\kiem-sau\venv`, rồi venv sâu một tầng ở gốc ổ cố định có `faster_whisper`, venv có cả `resemblyzer` đứng trước), cuối cùng python trên PATH.
  - Báo cáo kiểm chất lượng: máy không có resemblyzer chỉ có số đo giọng từng câu, không có độ giống cả bài (`ca_bai`); báo cáo vẫn ghi đủ json và html. Giọng chỉ có dấu giọng `.npy` (bản Arthur nhúng) thì không đem `.npy` so như mẫu âm thanh (trước đây ra điểm giả khoảng 0,39 rồi KHÔNG ĐẠT); báo cáo ghi chưa đo độ giống với mẫu, vẫn đo giọng từng câu so với cả bài.
- Không dùng API trả phí, không đọc khoá hay token nào. / No paid API, no keys or tokens read.

## 6. Lỗi và rủi ro đã biết / Known limits
<!-- SO-LOI:BEGIN -->
Sổ lỗi và bài học (tự sinh, đừng sửa tay trong khung này). Trang đầy đủ: `docs/so-loi-bai-hoc.html`. Lỗi cùng dấu vân tay lặp lần hai thì bắt buộc thêm luật khoá hoặc test và ghi `da-chong-lap`.

- chưa rõ ticket `1112-doc-cham-loi-giua-chung` (Đã kiểm chứng, doc-voice): Giọng clone máy Nhẹ đọc chậm và chết giữa chừng khi Edge lỗi một lượt. Phòng ngừa: Test `KiemTraTaiTruocVaChiuLoiMang.test_tu_dong_moi_phan_chi_goi_edge_mot_lan` đếm lượt Edge bằng số phần.; Test `test_mot_luot_edge_loi_khong_lam_chet_bai` khoá lượt đọc lại cấp câu.
<!-- SO-LOI:END -->

- Tốc độ phụ thuộc máy: máy yếu hoặc đang bận thì sinh chậm hơn thời gian thực, nghe ngay sẽ có chỗ chờ. / Speed depends on the PC; on a busy or weak CPU instant play may pause.
- Chế độ Nhẹ cần mạng (Edge TTS). Mạng chập giữa chừng thì app tự đọc lại câu đó tối đa 3 lượt (chờ 3 và 8 giây); mất mạng hẳn thì báo rõ câu nào, bấm lại cùng văn bản là đọc tiếp (v1.7.2). / Light engine needs network.
- Bản 1.0.0 (Đọc Giọng) không tự cập nhật được, cần tải tay. / v1.0.0 cannot auto-update; download manually.
- Chỉ nhập và dùng giọng khi bạn có quyền hợp pháp với giọng đó. / Only use voices you are legally allowed to use.
- Exe chưa ký số nên Windows SmartScreen có thể cảnh báo. / The exe is unsigned; SmartScreen may warn.
- Proxy: app mở từ tiến trình có `HTTPS_PROXY` trỏ về `127.0.0.1` mà cổng đã chết thì trước 1.6.0 ô Ngôn ngữ, ô Giọng trống. Từ 1.6.0 `ap_proxy_cho_app()` bỏ proxy máy này đã chết lúc mở, giữ proxy còn sống và proxy ở máy khác, và Arthur luôn được nạp trước danh sách Edge. / A dead local proxy no longer empties the voice list; Arthur is always loaded first.
- Bộ kiểm whisper: trước 1.6.0, lần đọc đầu mỗi phiên app đứng ở "Bật bộ kiểm đọc" nhiều phút. Gốc đo được: `model.bin` (483 MB) nằm trên ổ HDD (bộ nhớ đệm Hugging Face trỏ sang ổ cứng HDD), ổ đang bận thì ctranslate2 tự đọc theo khối nhỏ chỉ còn khoảng 0,1 MB/s, trong khi đọc khối 16 MB trên cùng ổ vẫn khoảng 44 MB/s; không phải do mạng hay torch. Từ 1.6.0 `doc_truoc_model()` đọc trước `model.bin` bằng khối 16 MB rồi mới nạp (file lạnh, ổ bận: 38,7 giây tới sẵn sàng, bản cũ quá 240 giây), nạp từ bộ nhớ đệm trước (`local_files_only`), chỉ tải khi chưa có, quá 180 giây (tải lần đầu 1.200 giây) thì bỏ kiểm, vẫn đọc tiếp. / Whisper checker: the model is pre-read in 16 MB blocks before loading, because small reads on a busy HDD crawl; it still gives up after a time limit instead of hanging.
- Test giao diện: bộ thông dịch Tcl của `App` bị bộ gom rác huỷ ở luồng phụ thì cả tiến trình test chết (`Tcl_AsyncDelete`, mã 3). Test mới có `App` phải mở qua `mo_app_an()`; mở `App()` hay `tk.Tk()` trực tiếp trong file test thì test khoá báo đỏ. / A Tk interpreter destroyed on a worker thread kills the test process; every test App must use `mo_app_an()`.
- Đóng app khi đang đọc / Closing while reading: đóng cửa sổ lúc luồng sinh hay luồng phát (daemon) còn sống, các lệnh `self.after` còn chờ gọi vào Tk đã huỷ có thể làm sập cả tiến trình (cùng lớp `Tcl_AsyncDelete`). `_thoat` đặt `self._dang_song=False`, dừng phát, báo `_dung_clone`, chờ luồng sinh (`_luong_sinh.join` tối đa 3 giây) rồi mới huỷ cửa sổ; mọi callback nền đi qua `_an_toan_after` (bỏ qua khi app đang đóng), và luồng phát `phat_luong._chay` không để exception nào thoát ra (bọc callback và đóng thiết bị trong `finally`). Khoá bằng `KiemTraGiongCloneDaNgonNgu.test_dong_app_*`. / Closing the window while generation or playback threads are alive no longer crashes the process.
- CI `kiem` đỏ ở 1.5.0 và 1.6.0: `doc_voice.py` gán `phat_cb = None` rồi `def phat_cb` trong nhánh `if luong:`, pyflakes báo định nghĩa lại; CI chỉ lint `doc_voice.py` nên 3 lỗi ở file khác không ai thấy, và cổng `phat-hanh.ps1` chỉ chạy unittest. Từ 1.6.1 hàm có tên riêng `_phat_cb`, CI lint mọi file .py, và `KiemTraMaSachCongKhai` trong bộ test đỏ khi còn lỗi pyflakes, cảnh báo cú pháp hay chữ nội bộ. / CI lint failure since 1.5.0, fixed in 1.6.1; every tracked .py file is linted and the test suite carries the same check.
- Bỏ đường dẫn máy ghi cứng (1.6.1, bản nộp chấm đầu): máy có Studio mà `config.json` không có `voxcpm_python` thì Chuẩn cao khởi động nguội báo thiếu python VoxCPM, và kiểm chất lượng rơi xuống python trên PATH không có resemblyzer rồi sập `KeyError: 'ca_bai'` khi ghi báo cáo. Đã sửa trước khi phát hành: tự tìm python như mục 5, báo cáo không đòi `ca_bai`; khoá bằng test `test_python_voxcpm_tu_lenh_studio_khi_khong_dat_gi`, `test_python_voxcpm_do_venv_mot_tang_o_goc_o`, `test_python_kiem_chon_venv_co_resemblyzer`, `test_chi_do_giong_tung_cau_khong_co_ca_bai_van_luu_bao_cao`, `test_dau_giong_npy_khong_dem_so_nhu_mau_am_thanh`. / Removing hard-coded paths first broke the cold GPU start and the quality report; fixed before release with auto-detect and lock tests.

- Đọc chậm và chết giữa chừng ở máy Nhẹ (sửa 11/12/2026, sơ đồ `docs/so-do-loi/doc-voice-loi-1112-doc-cham-loi-giua-chung.html`): ở mức mặc định Tự động theo kịch bản, `_mot_vong` tải trước Edge bằng khoá `(chữ, muc)` còn `MayDocNhe.sinh` tìm bằng `(chữ, sac)`, nên bản tải trước không bao giờ được dùng và mỗi phần gọi Edge hai lần (đo: 11 phần, 21 lượt); một lượt Edge lỗi sau 4 lần thử thì cả bài dừng. Nay tải trước dùng đúng sắc thái của từng phần (11 phần, 11 lượt, cùng chữ, nhịp, cao độ như bản cũ), `chuan_bi` huỷ lượt tải còn xếp hàng khi nhảy câu, và `DocDaiClone._goi_may_chiu_loi` chờ 3 rồi 8 giây đọc lại đúng câu lỗi trước khi báo lỗi rõ câu nào (câu đã đọc giữ lại để chạy tiếp). Không đổi thông số đọc. Khoá bằng lớp test `KiemTraTaiTruocVaChiuLoiMang`. / Light engine: prefetch now uses each part's own emotion key (one Edge request per part instead of two) and a single failed Edge request is retried instead of stopping the whole read.

- Tự ngắt nghỉ trên giọng Edge: chỗ nghỉ ở dấu câu do Edge quyết (phẩy 0,32 giây, chấm 0,95 giây, cao hơn mức vừa của giọng clone 0,65 giây), mức ngắn, vừa, dài chỉ tác động lên giọng clone; chia nhỏ nhiều lượt Edge sẽ làm khoảng lặng dài hơn 1,05 giây mỗi chỗ. Giọng Edge NamMinh đôi lúc trả `NoAudioReceived` với câu ngắn gửi riêng (phía dịch vụ), HoaiMy và William không gặp trong lúc đo. / Edge decides its own pause length at punctuation; the 3 levels act on clone voices only.

## 7. Phiên bản / Versions
| Bản / Version | Nội dung / Changes |
|---|---|
| 1.5.0 | Chế độ Nhẹ trên CPU, gói giọng `.dgvoice`, Đọc kịch bản YouTube một nút, nghe ngay, mức cảm xúc Tự động theo kịch bản, bản Arthur có sẵn (nhúng dấu giọng, không mẫu âm thanh), tự cập nhật giữ lựa chọn người dùng. / CPU Light engine, voice packs, one-button YouTube script reading, instant play, auto emotion level, Arthur built in as a voice fingerprint, no audio sample. |
| 1.6.0 | Kiểm chất lượng bản đọc và Chạy nhiều kịch bản, Kiểm kịch bản trước khi đọc, chuẩn hoá số, giờ, ngày, điện thoại, đọc lại phần lỗi bằng biến thể, tiến độ khi đọc, Arthur luôn có sẵn kể cả khi mạng hay proxy lỗi, bỏ proxy máy này đã chết, bộ kiểm whisper không còn treo, dấu giọng Arthur nằm trong kho. / Quality check and batch scripts, script pre-check, better number and time normalisation, retry with variations, progress line, Arthur always available even when network or proxy fails, dead local proxy cleanup, whisper checker no longer hangs, Arthur fingerprint in the repo. |
| 1.6.1 | CI `kiem` xanh: sửa lỗi pyflakes `phat_cb`, lint và biên dịch mọi file .py, test khoá trong bộ test; chế độ Chuẩn cao và kiểm chất lượng không ghi cứng đường dẫn máy (Cài đặt, biến môi trường, tự tìm DG Voice Studio); kho công khai không còn chữ nội bộ. / Green CI: pyflakes fix, every .py file linted and compiled, lock test; no hard-coded machine paths (settings, environment variables, auto-detect); no internal notes in the public repo. |
| 1.7.0 | Đọc đa ngôn ngữ cho giọng clone: giọng nguồn Edge bản địa theo ngôn ngữ (es-ES/es-MX/fr-FR...), chuẩn hoá và kiểm whisper theo ngôn ngữ, giọng clone chọn được dưới mọi ngôn ngữ và 22 vùng tiếng Tây Ban Nha có tên hiển thị rõ; sửa crash đóng app khi đang đọc. / Multi-language clone reading: native Edge source voice per language, language-aware normalization and whisper check, clone voices selectable under every language and all 22 Spanish regions; fixed the close-while-reading crash. |
| 1.7.1 | Tự ngắt nghỉ khi đọc: nghỉ ở dấu câu, xuống dòng, liên từ trong câu dài; công tắc và 3 mức Ngắn, Vừa, Dài (mặc định bật, Vừa); không tách chủ ngữ khỏi "thì", "mà". / Automatic pauses at punctuation, line breaks and conjunctions in long sentences; switch and 3 levels (default on, Medium); never splits the subject from "thì", "mà". |

## 8. Nhật ký / Work log
Nhật ký chi tiết (mã việc, người chấm) giữ ở kho nội bộ; ở đây chỉ ghi theo bản. / Detailed internal log is kept outside this public repo.

| Ngày / Date | Bản / Version | Ai làm (vai, model) / Who | Đổi gì / Change | Kết quả / Result |
|---|---|---|---|---|
| 18/10/2026 | 1.6.0 | backend | Arthur luôn có sẵn khi mở app, bỏ proxy máy này đã chết, giới hạn chờ bộ kiểm whisper, kiểm chất lượng, kiểm kịch bản (commit 1cc2d42) | Người chấm độc lập trả lại vòng 1: cả bộ test một tiến trình sập sau 26 test, whisper chưa rõ gốc |
| 19/10/2026 | 1.6.0 | backend, Claude Opus 5.5 | `mo_app_an()` cho mọi App trong test cùng lớp khoá `KiemTraTkChiHuyOLuongChinh`; `doc_truoc_model()` đọc trước model whisper bằng khối 16 MB (commit db97be0) | Người chấm độc lập PASS vòng 2; phát hành v1.6.0 |
| 19/10/2026 | 1.6.1 | backend, Claude Opus 5.5 | Sửa lỗi pyflakes `phat_cb` và 3 lỗi lint khác; CI lint mọi file .py; lớp khoá `KiemTraMaSachCongKhai`, `KiemTraDuongMayKhongGhiCung`; đường dẫn máy thay bằng Cài đặt, biến môi trường, tự tìm; bỏ chữ nội bộ khỏi kho công khai (commit b5431b1) | Người chấm độc lập trả lại vòng 1: Chuẩn cao khởi động nguội không tìm ra python VoxCPM, kiểm chất lượng thiếu resemblyzer và sập `ca_bai` |
| 19/10/2026 | 1.6.1 | backend, Claude Opus 5.5 | `python_voxcpm()` tự tìm python VoxCPM (lệnh chạy Studio, venv một tầng ở gốc ổ), `tim_python_nang()` tự tìm venv kiểm sâu, báo cáo không đòi `ca_bai`, dấu giọng `.npy` không đem so như mẫu âm thanh, `daemon.log` đóng sau khi bật, `.gitignore` thêm `bo_dem_dich.json`, 5 test khoá | Chờ người chấm độc lập vòng 2; chưa push, chưa phát hành |
| 11/12/2026 | v1.7.2 | backend, Claude Opus 5.5 | Tải trước Edge đúng khoá sắc thái ở mức Tự động (bỏ lượt gọi Edge thừa), huỷ lượt tải thừa khi nhảy câu, đọc lại câu khi Edge chập thay vì dừng cả bài; test `KiemTraTaiTruocVaChiuLoiMang` | Bài mẫu 11 phần: lượt gọi Edge 21 xuống 11; 1 lượt Edge lỗi: bài cũ chết ở câu 2, bài mới xong 11/11; người chấm độc lập PASS (không P0, P1); còn P2: bấm Dừng đúng lúc Edge lỗi thì báo lỗi thay vì đã dừng, lỗi không phải mạng cũng thử lại 3 lượt |
| 17/11/2026 | chưa đặt số bản | backend, Claude Sonnet 5.5 | Tự nhận diện và tự ngắt nghỉ khi đọc: `ngat_nghi.py` (tách câu, mệnh đề, liên từ; bảng 3 mức; công tắc), `chia_phan_clone` và `lang_sau` dùng chỗ ngắt mới, đường Edge chỉ chèn phẩy ở liên từ, hộp Cài đặt có công tắc và mức, `do_ngat_nghi.py` và test `silencedetect`; bảng mức vừa hạ đã trừ phần im sẵn của giọng sau khi đo thật | 9 test ngắt nghỉ OK; Arthur đo bằng silencedetect: tắt 1 khoảng từ 0,5 giây, bật 4 khoảng, phẩy 0,32 đến 0,34, chấm 0,64 đến 0,65, hết đoạn 0,94 giây; chờ người chấm khác hãng, chưa push, chưa phát hành |
| 19/10/2026 | 1.6.2 | backend | Thư mục Voice_Training trong app để lưu và hiển thị giọng đã train; nạp giọng từ file âm thanh hoặc gói; tự động nhận diện giọng từ DG Voice Studio; thanh hiển thị cây thư mục kết quả (ket_qua/) và thông báo mở thư mục khi chuyển đổi xong; tạo logo và bộ icon chuyên nghiệp trong assets/ | 181/181 test OK, giao diện và đóng gói hoàn tất |
| 24/11/2026 | 1.7.0 | backend, Claude Opus 4.8 | Đọc đa ngôn ngữ cho giọng clone: `may_nhe` chọn giọng nguồn Edge bản địa theo ngôn ngữ (`GIONG_NGUON_THEO_NGON_NGU`, dấu giọng nguồn tính lười mỗi giọng, `doi(g_src=...)`); `giong_clone` chuẩn hoá và whisper theo ngôn ngữ (`chuan_hoa`, `chu_cho_wer`, `ma_2_chu`, `KiemDoc.nghe(lang)`), `DocDaiClone(ngon_ngu, giong_nguon)`; `doc_voice` cho giọng clone hiện ở mọi ngôn ngữ và truyền giọng nguồn bản địa; nhập một giọng mẫu (ElevenLabs) thành giọng tiếng Tây Ban Nha. Sửa crash đóng app khi đang đọc (`_an_toan_after`, `_thoat` chờ luồng sinh, `phat_luong` không để exception thoát). Thêm `KiemTraDaNgonNgu`, `KiemTraGiongCloneDaNgonNgu`; sửa lint `tao_logo.py` và đường dẫn nội bộ trong docs | 192/192 test OK (5 skip), sinh thật câu tiếng Tây Ban Nha đạt (giọng nguồn Alvaro es-ES) |
| 24/11/2026 | 1.7.0 | backend, Claude Opus 5.5 | Bộ test vẫn in `RuntimeError: main thread is not in main loop` từ luồng tự dịch (`_tu_dich`) gọi `self.after(0, ...)` trần. Đổi toàn bộ 55 lệnh hẹn 0 ms sang `_an_toan_after`; test khoá `test_luong_nen_khong_goi_after_tran` (đỏ trên bản cũ, xanh trên bản sửa) | 193/193 test OK (5 skip), không còn lỗi luồng trong log |
| 24/11/2026 | 1.7.0 | backend, Claude Opus 5.5 | Nhúng giọng Tây Ban Nha cho mọi máy: `GIONG_CLONE["tay-ban-nha-elevenlabs"]` (es-ES), dấu giọng `giong_nhung/tay-ban-nha-elevenlabs/se.npy` vào git và vào exe (`dong-goi.ps1` nhúng mọi `giong_nhung/*/se.npy`, không âm thanh mẫu). Nút Voice Training mở `gc.THU_MUC_GIONG` (trong exe `THU_MUC_TRAINING` là thư mục giải nén tạm). Test `test_giong_tay_ban_nha_nhung_san_cho_moi_may`, `test_nut_voice_training_mo_kho_giong_that`. Phát hành v1.7.0 gộp cả 1.6.2 chưa phát hành | 195/195 test OK (5 skip); sinh thật es-MX bằng giọng Tây Ban Nha, whisper nghe lại đúng ("Tiene tres cachorros") |
| 24/11/2026 | 1.7.0 | backend, Claude Opus 5.5 | Phát hành v1.7.0 bằng `phat-hanh.ps1 -Ban 1.7.0 -Dang` (commit 5224410, tag v1.7.0). Thử đường thành viên: exe v1.6.1 tải từ Releases, APPDATA tách biệt, `--tu-thu` thấy 1.7.0, tự tải, kiểm digest, thay exe; mở lại ra v1.7.0 và tự xoá `.old.exe` | Release latest = v1.7.0, digest khớp sha256 3345cfd2…; bản v1.0.0 (`DocGiong.exe`) vẫn không tự lên được (xem docs/PHAT-HANH.md) |
| 26/11/2026 | 1.7.1 | backend, Claude Opus 5.5 | Làm lại tự ngắt nghỉ theo người chấm vòng 1: gộp main v1.7.0 (giữ bản main cho `tao_logo.py`, `docs/BAO-CAO-VOICE-TRAINING-LOGO.md`); bỏ BOM ở `do_ngat_nghi.py`; liên từ chia `LIEN_TU_MANH` và `LIEN_TU_YEU` ("thì", "mà" chỉ là phương án cuối, không ngắt khi 3 từ trước có liên từ); test `test_cau_dai_khong_tach_chu_ngu_khoi_thi`, `test_thi_chi_la_phuong_an_cuoi`; đặt số bản 1.7.1, `docs/RELEASE-v1.7.1.md` | 206 test, 1 đỏ ở chữ nội bộ trong chú thích test, đã sửa; Arthur đo trên mã đã gộp: tắt 1 khoảng từ 0,5 giây, bật mức vừa 4 khoảng, phẩy 0,32 đến 0,33, chấm 0,63 đến 0,64, hết đoạn 0,94 giây; chưa push, chưa phát hành |

