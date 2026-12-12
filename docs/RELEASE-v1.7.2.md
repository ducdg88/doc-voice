## Đọc Voice v1.7.2

Tiếng Việt | [English](#english)

Mở app là tự cập nhật, giữ nguyên giọng đã nhập, ngôn ngữ, cài đặt. Giọng, tốc độ, cao độ, cảm xúc giữ y như bản trước.

### Sửa
- **Giọng clone đọc nhanh hơn**: ở mức cảm xúc "Tự động theo kịch bản", mỗi đoạn trước đây gọi dịch vụ Edge hai lần (một lần tải trước bị bỏ). Nay mỗi đoạn chỉ gọi một lần, đoạn sau được tải sẵn đúng lúc đoạn trước đang đọc.
- **Không còn dừng giữa chừng vì mạng chập**: một câu bị Edge lỗi thì app chờ vài giây rồi đọc lại đúng câu đó (tối đa 3 lượt). Vẫn lỗi thì app báo rõ câu nào và giữ các câu đã đọc; bấm lại cùng văn bản là đọc tiếp từ chỗ dừng.
- Nhảy sang câu khác thì app huỷ các lượt tải trước không còn cần, đỡ tốn lượt gọi Edge.

### Mới (từ v1.7.1, chưa phát hành trước đó)
- **Tự ngắt nghỉ khi đọc**: nghỉ ở dấu phẩy, chấm phẩy, hai chấm (khoảng 0,3 giây), dấu chấm, hỏi, than (khoảng 0,6 giây), xuống dòng (khoảng 0,9 giây). Câu dài trên 25 từ không có dấu thì ngắt nhẹ trước liên từ như "và", "nhưng", "vì"; không tách chủ ngữ khỏi "thì", "mà".
- **Công tắc và 3 mức** trong Cài đặt: Ngắn, Vừa, Dài. Mặc định bật, mức Vừa; cài đặt đã lưu giữ nguyên.

---

### English

The app updates itself on launch and keeps your imported voices, language and settings. Voice, speed, pitch and emotion are unchanged.

**Fixes**
- **Faster clone voice reading**: with emotion set to "Automatic by script", each part used to call the Edge service twice (one prefetch was thrown away). Now each part calls it once, and the next part is prefetched while the current one plays.
- **No more stopping midway on a network glitch**: when Edge fails on a sentence, the app waits a few seconds and reads that same sentence again (up to 3 tries). If it still fails, the app names the sentence and keeps what was already read; press read again with the same text to continue from where it stopped.
- Jumping to another sentence cancels prefetches that are no longer needed.

**New (from v1.7.1, not released before)**
- **Automatic pauses while reading** at commas, semicolons and colons (about 0.3 s), full stops, question and exclamation marks (about 0.6 s) and line breaks (about 0.9 s). Sentences over 25 words without punctuation get a light pause before conjunctions such as "and", "but", "because".
- **Switch and 3 levels** in Settings: Short, Medium, Long. Default is on, Medium; saved settings are kept.
