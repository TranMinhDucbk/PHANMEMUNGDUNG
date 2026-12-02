# Hướng dẫn sử dụng web KTPMUD

Hệ thống giúp sinh viên ngành **ET1** (Kỹ thuật Điện tử - Viễn thông, ĐHBK Hà Nội) nhập điểm, theo dõi **GPA** từng kỳ và **CPA** tích lũy theo đúng quy chế đào tạo.

> Đồ án môn Kĩ thuật phần mềm ứng dụng, **không phải hệ thống chính thức của Đại học Bách khoa Hà Nội**. Tài khoản ở đây là tài khoản riêng của hệ thống này, **không dùng** mật khẩu tài khoản trường.

Cập nhật đến: chặng 4 (đăng ký, đăng nhập, quên mật khẩu, tổng quan, nhập điểm). Kế hoạch học tập, What-if, dự báo và trang quản trị sẽ bổ sung ở các chặng sau.

---

## 1. Mở trang web

**Trên máy đang phát triển:**

1. Mở cmd tại thư mục dự án, bật môi trường ảo rồi chạy máy chủ:
   ```
   .venv\Scripts\activate
   uvicorn backend.main:app --reload
   ```
2. Mở trình duyệt, vào **`http://127.0.0.1:8000/`**.
3. Để nguyên cửa sổ cmd trong lúc dùng web (tắt cmd là web dừng). Ở giai đoạn này, **mã xác thực email hiện trong cửa sổ cmd** thay vì gửi vào hộp thư.

Trang gốc tự chuyển: đã đăng nhập thì vào **Tổng quan**, chưa đăng nhập thì vào **Đăng nhập**.

Web dùng được trên máy tính và điện thoại (giao diện tự xếp lại theo màn hình).

---

## 2. Đăng ký tài khoản

Cần: email sinh viên đuôi **`@sis.hust.edu.vn`**, mã số sinh viên, khóa.

**Bước 1: nhận mã xác thực**

1. Ở trang Đăng nhập, bấm **Chưa có tài khoản? Đăng ký**.
2. Nhập email sinh viên → **Gửi mã xác thực**.
3. Mở hộp thư (trên máy phát triển: xem cửa sổ cmd), lấy **mã 6 số**. Mã có hiệu lực **10 phút** và chỉ dùng được **một lần**.

**Bước 2: điền thông tin**

Màn hình tự chuyển sang bước 2, email đã được điền sẵn.

| Ô | Ghi chú |
|---|---|
| Mã xác thực | 6 chữ số vừa nhận |
| Mã số sinh viên | Chữ và số, 4–12 ký tự |
| Khóa | Ví dụ `69` |
| Họ và tên đệm, Tên | |
| Tên đăng nhập | 3–50 ký tự: chữ, số, `_`, `.`. Dùng để đăng nhập; sau này hiện trên bình luận **thay cho email** |
| Mật khẩu, Nhập lại | Ít nhất 8 ký tự |

Bấm **Tạo tài khoản** → hệ thống tự đăng nhập và chuyển sang **Tổng quan**.

**Nếu gặp lỗi:**

| Thông báo | Cách xử lý |
|---|---|
| Chỉ nhận email có đuôi @sis.hust.edu.vn | Dùng email sinh viên |
| Vui lòng chờ 60 giây rồi gửi lại | Mỗi email chỉ gửi mã 1 lần/phút; nút **Gửi lại mã** tự mở lại sau khi đếm ngược xong |
| Mã không đúng. Còn N lần thử | Kiểm tra lại mã; dùng **mã mới nhất** (gửi lại thì mã cũ hết hiệu lực) |
| Nhập sai quá nhiều lần, mã đã bị hủy / Mã không hợp lệ hoặc đã hết hạn | Bấm **Gửi lại mã** để nhận mã mới |
| Email này đã có tài khoản | Dùng **Quên mật khẩu** |
| Tên đăng nhập đã được dùng / MSSV này đã có tài khoản | Chọn tên khác / kiểm tra lại MSSV |
| Hai lần nhập mật khẩu không khớp | Gõ lại ô Nhập lại mật khẩu |

Muốn dùng email khác: bấm **Đổi email** ở bước 2.

---

## 3. Đăng nhập, đăng xuất

1. Nhập **tên đăng nhập** (không phải email) và mật khẩu → **Đăng nhập**.
2. Sai tên hoặc sai mật khẩu đều báo chung "Sai tên đăng nhập hoặc mật khẩu" (để người khác không dò được tên nào có thật).
3. Phiên đăng nhập kéo dài **60 phút**. Hết hạn thì web tự quay về trang đăng nhập với thông báo "Phiên đăng nhập đã hết hạn".
4. **Đăng xuất**: nút ở góc phải thanh trên cùng. Dùng máy chung thì nhớ đăng xuất.

---

## 4. Quên mật khẩu

1. Trang Đăng nhập → **Quên mật khẩu**.
2. Nhập email đã đăng ký → **Gửi mã xác thực**.
3. Lấy mã 6 số, nhập cùng **mật khẩu mới** (2 lần) → **Đặt lại mật khẩu**.
4. Web quay về trang Đăng nhập với thông báo xanh "Đã đặt lại mật khẩu". Đăng nhập bằng mật khẩu mới; mật khẩu cũ không dùng được nữa.

Màn hình luôn báo "Nếu email hợp lệ, mã xác thực đã được gửi..." dù email có tài khoản hay không, để không lộ ai đang dùng hệ thống. Không nhận được mã thì kiểm tra lại email đã đăng ký.

---

## 5. Thanh điều hướng

Sau khi đăng nhập, thanh trên cùng có:

| Mục | Nội dung |
|---|---|
| **Tổng quan** | CPA, tín chỉ tích lũy, GPA từng kỳ |
| **Kết quả học tập** | Nhập, sửa, xóa điểm |
| Kế hoạch học tập | (màu xám) sắp có |
| Tên đăng nhập, **Đăng xuất** | Góc phải |

Mục đang mở được tô đỏ. Trên điện thoại, menu nằm ở dòng riêng, kéo ngang được.

---

## 6. Tổng quan

- **Khối đỏ**: **CPA** (thang 4), **tín chỉ tích lũy**, số học kỳ đã có điểm, GPA kỳ gần nhất.
- **GPA từng học kỳ**: biểu đồ cột (di chuột vào cột để xem chi tiết) và bảng số liệu bên dưới.
- Chưa nhập điểm nào: hiện hướng dẫn sang trang **Kết quả học tập**.

**Cách hệ thống tính (theo quy chế):**

| Chỉ số | Cách tính |
|---|---|
| **GPA kỳ** | Trung bình hệ 4 theo tín chỉ của **mọi môn học trong kỳ đó**, kể cả môn bị F |
| **CPA** | Trung bình hệ 4 theo tín chỉ của **mọi môn đã học, mỗi môn lấy lần điểm cao nhất** |
| **Tín chỉ tích lũy** | Tổng tín chỉ các môn đạt (từ D trở lên), mỗi môn tính một lần |
| Không tính | Giáo dục thể chất, Giáo dục quốc phòng, Ngoại ngữ (vẫn nhập được để theo dõi) |

Vì vậy **CPA không phải trung bình cộng các GPA kỳ**. Ví dụ: kỳ 1 bị F môn Đại số (GPA kỳ 1 = 1.90), kỳ 2 học lại được B (GPA kỳ 2 = 3.00) → CPA = 3.10, vì CPA chỉ lấy lần B của Đại số, bỏ lần F.

---

## 7. Kết quả học tập (nhập điểm)

### Nhập điểm

1. Menu **Kết quả học tập**. Môn học được chia theo **kỳ khuyến nghị** của chương trình đào tạo; bấm vào tên kỳ để mở/gập.
2. Tìm môn: gõ mã hoặc tên vào ô **Tìm theo mã hoặc tên môn** (ví dụ `giải tích`, `ET2000`).
3. Ở môn đã học:
   - Chọn **học kỳ đã học** ở ô bên phải (ví dụ *HK1 2024–2025*; *Hè* = kỳ hè).
   - Gõ **điểm tổng kết hệ 10**, ví dụ `8.5` hoặc `8,5`. Tối đa 1 chữ số thập phân, từ 0 đến 10.
   - Môn **đang học**: chọn học kỳ, **để trống** ô điểm.
4. Bấm **Lưu bảng điểm** ở thanh dưới cùng màn hình. Có thể nhập nhiều môn rồi lưu một lần.
5. Thông báo xanh cho biết số lần học vừa thêm / cập nhật và **CPA mới**.

Điểm lấy ở đâu: điểm **tổng kết hệ 10** của từng môn trên trang của trường. Điểm chữ (A, B+…) và hệ 4 được hệ thống tự quy đổi.

### Học lại, học cải thiện

Bấm **+ Lần học lại** dưới tên môn → thêm một dòng mới → chọn học kỳ học lại và nhập điểm → Lưu. Mỗi lần học là một dòng; CPA tự lấy lần cao nhất, GPA của từng kỳ vẫn tính đúng lần học trong kỳ đó.

### Sửa điểm

Sửa số trong ô điểm → **Lưu bảng điểm**. Học kỳ của lần học đã lưu bị khóa; muốn đổi học kỳ thì **Xóa** lần đó rồi thêm lại.

### Xóa một lần học

Bấm **Xóa** cạnh dòng đó → xác nhận → xóa ngay, CPA được tính lại. Dòng chưa lưu thì chỉ bị bỏ khỏi màn hình.

### Thông báo lỗi khi lưu

| Thông báo | Nghĩa |
|---|---|
| có điểm nhưng chưa chọn học kỳ | Chọn học kỳ cho môn đó |
| điểm phải từ 0 đến 10, tối đa 1 chữ số thập phân | Sửa ô điểm bị tô đỏ |
| hai lần học trùng học kỳ | Một môn không thể học 2 lần trong cùng 1 kỳ |
| Không có điểm nào thay đổi | Chưa sửa gì, hoặc môn mới chưa chọn học kỳ |

Có lỗi ở bất kỳ dòng nào thì **chưa dòng nào được lưu**; sửa hết các ô đỏ rồi lưu lại.

Rời trang khi còn **thay đổi chưa lưu**, trình duyệt sẽ hỏi lại để tránh mất dữ liệu.

---

## 8. Tài khoản quản trị

Tài khoản quản trị do người vận hành hệ thống tạo (không đăng ký trên web được). Quản trị viên **không xem được điểm** của từng sinh viên. Trang quản trị (danh sách tài khoản, khóa/mở tài khoản, thống kê chung, kiểm duyệt bình luận) sẽ có ở chặng sau.

---

## 9. Câu hỏi thường gặp

**Có cần mật khẩu tài khoản trường không?** Không. Hệ thống không bao giờ hỏi và không kết nối với tài khoản trường; điểm do sinh viên tự nhập.

**Ai xem được điểm của tôi?** Chỉ chính bạn (khi đã đăng nhập). Quản trị viên cũng không xem được.

**CPA ở đây khác trên trang trường?** Kiểm tra: đã nhập đủ môn chưa; điểm hệ 10 đúng chưa; môn học lại đã nhập đủ các lần chưa. Hệ thống không tính GDTC, GDQP, ngoại ngữ vào CPA.

**Mật khẩu được lưu thế nào?** Mật khẩu được mã hóa một chiều (bcrypt) trước khi lưu; ngay cả người quản trị cũng không đọc được.
