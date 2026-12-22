# Hướng dẫn sử dụng web KTPMUD

Hệ thống giúp sinh viên ngành **ET1** (Kỹ thuật Điện tử - Viễn thông, ĐHBK Hà Nội) nhập điểm, theo dõi **GPA** từng kỳ và **CPA** tích lũy theo đúng quy chế đào tạo.

> Đồ án môn Kĩ thuật phần mềm ứng dụng, **không phải hệ thống chính thức của Đại học Bách khoa Hà Nội**. Tài khoản ở đây là tài khoản riêng của hệ thống này, **không dùng** mật khẩu tài khoản trường.

Cập nhật đến: bản nộp cuối kỳ (12/2026): đăng ký, đăng nhập, quên mật khẩu, tổng quan (kèm điều kiện tốt nghiệp, thời khóa biểu kỳ này), nhập điểm + học phần điều kiện dạng tick, kế hoạch học tập (lộ trình, dự báo, mục tiêu CPA), thời khóa biểu, đánh giá ứng dụng, trang quản trị.

> Phần **dự báo, độ khó môn, xác suất đạt CPA** dùng mô hình học máy huấn luyện trên **dữ liệu GIẢ LẬP** (600 sinh viên, hiệu chỉnh theo khảo sát 37 sinh viên ET1): chỉ để tham khảo.

---

## 1. Mở trang web

**Trên mạng:** vào **https://phanmemungdung.onrender.com**. Máy chủ miễn phí "ngủ" sau 15 phút không ai dùng: lần mở đầu tiên có thể chờ khoảng **1 phút**, sau đó chạy bình thường. Mã xác thực email được **gửi thật vào hộp thư sinh viên**.

**Trên máy đang phát triển:**

1. Mở cmd tại thư mục dự án, bật môi trường ảo rồi chạy máy chủ:
   ```
   .venv\Scripts\activate
   uvicorn backend.main:app --reload
   ```
2. Mở trình duyệt, vào **`http://127.0.0.1:8000/`**.
3. Để nguyên cửa sổ cmd trong lúc dùng web (tắt cmd là web dừng). Ở giai đoạn này, **mã xác thực email hiện trong cửa sổ cmd** thay vì gửi vào hộp thư.

Trang gốc tự chuyển: chưa đăng nhập thì vào **Đăng nhập**; sinh viên đã đăng nhập vào **Tổng quan**; quản trị viên vào **Quản trị**.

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
| **Tổng quan** | CPA, tín chỉ tích lũy, GPA từng kỳ, điều kiện tốt nghiệp, thời khóa biểu kỳ này |
| **Kết quả học tập** | Kỳ hiện tại + môn đang học, học phần điều kiện (tick), nhập / sửa / xóa điểm |
| **Kế hoạch học tập** | Lộ trình đến khi tốt nghiệp, dự báo điểm, mục tiêu CPA |
| **Thời khóa biểu** | Xếp lớp từ file của trường, lưu thời khóa biểu đang học |
| **Đánh giá** | Đánh giá ứng dụng, xem đánh giá của mọi người |
| Tên đăng nhập, **Đăng xuất** | Góc phải |

Tài khoản quản trị chỉ thấy **Quản trị** và **Đánh giá**. Mở trang không dành cho mình (ví dụ quản trị viên mở Kết quả học tập) thì web tự chuyển về trang chính của mình.

Mục đang mở được tô đỏ. Trên điện thoại, menu nằm ở dòng riêng, kéo ngang được.

---

## 6. Tổng quan

- **Khối đỏ**: **CPA** (thang 4), **tín chỉ tích lũy**, số học kỳ đã có điểm, GPA kỳ gần nhất.
- **GPA từng học kỳ**: biểu đồ cột (di chuột vào cột để xem chi tiết) và bảng số liệu bên dưới.
- Chưa nhập điểm nào: hiện hướng dẫn sang trang **Kết quả học tập**.
- **Điều kiện tốt nghiệp**: danh sách kiểm tra 7 mục, dấu ✓ xanh = đạt, dấu ! đỏ = chưa: tín chỉ tích lũy, CPA ≥ 2,0, đồ án / thực tập tốt nghiệp, Giáo dục quốc phòng, Giáo dục thể chất, Tiếng Anh cơ sở, chứng chỉ ngoại ngữ chuẩn đầu ra. Dòng cuối cho biết số tín chỉ từng bị F so với ngưỡng hạ bậc xếp loại. Đây là **ước tính** từ dữ liệu bạn nhập, không thay cho xét tốt nghiệp chính thức.
- **Thời khóa biểu kỳ này**: bảng tuần và bảng lớp của thời khóa biểu đã lưu cho kỳ hiện tại (chưa có thì hiện kỳ gần nhất, hoặc nút **Nhập TKB kỳ này**).

**Cách hệ thống tính (theo quy chế):**

| Chỉ số | Cách tính |
|---|---|
| **GPA kỳ** | Trung bình hệ 4 theo tín chỉ của **mọi môn học trong kỳ đó**, kể cả môn bị F |
| **CPA** | Trung bình hệ 4 theo tín chỉ của **mọi môn đã học, mỗi môn lấy lần điểm cao nhất** |
| **Tín chỉ tích lũy** | Tổng tín chỉ các môn đạt (từ D trở lên), mỗi môn tính một lần |
| Không tính | Giáo dục thể chất, Giáo dục quốc phòng, Ngoại ngữ (khai báo bằng tick ở trang Kết quả học tập) |

Vì vậy **CPA không phải trung bình cộng các GPA kỳ**. Ví dụ: kỳ 1 bị F môn Đại số (GPA kỳ 1 = 1.90), kỳ 2 học lại được B (GPA kỳ 2 = 3.00) → CPA = 3.10, vì CPA chỉ lấy lần B của Đại số, bỏ lần F.

---

## 7. Kết quả học tập (nhập điểm)

Trang có 3 phần từ trên xuống: **Kỳ hiện tại + môn đang học**, **Học phần điều kiện**, **Bảng điểm**.

### Kỳ hiện tại và môn đang học

1. Ô **Kỳ hiện tại**: hệ thống tự đoán theo ngày (tháng 9 – tháng 1: học kỳ 1; tháng 2 – 6: học kỳ 2; tháng 7 – 8: kỳ hè). Đoán sai thì chọn lại; trình duyệt nhớ lựa chọn, các trang Kế hoạch và Thời khóa biểu dùng chung.
2. **Môn đang học kỳ này**: gõ mã hoặc tên môn (có gợi ý), bấm **Thêm**. Môn hiện thành thẻ nhỏ; bấm **×** để bỏ.
3. Cách nhanh hơn: đăng ký xong thì vào trang **Thời khóa biểu**, chọn đúng lớp đang học và bấm **Lưu làm TKB đang học** (mục 9): các môn tự thành môn đang học.
4. Kế hoạch coi môn đang học là sẽ học xong. Cuối kỳ có điểm thì điền vào bảng điểm (môn đang học nằm ở kỳ hiện tại, ô điểm trống).

### Học phần điều kiện (không tính CPA)

Giáo dục quốc phòng, tiếng Anh, Giáo dục thể chất **không cần nhập điểm**: chỉ tick môn đã qua rồi bấm **Lưu học phần điều kiện**. Môn đã có điểm đạt trong bảng điểm cũ tự hiện là đã qua (ghi "đã có điểm"). Các môn này không còn hiện trong bảng điểm.

| Nhóm | Cách khai báo | Chưa tick thì |
|---|---|---|
| **Giáo dục quốc phòng – an ninh** (4 môn) | Tick từng môn, hoặc **Tick cả 4** | Kế hoạch xếp vào **kỳ hè gần nhất** |
| **Tiếng Anh** | Tick **Đã có chứng chỉ ngoại ngữ / được miễn** → coi như xong cả 5 môn, hiện dòng chú ý điều kiện chứng chỉ khi xét tốt nghiệp (có nút **Bỏ qua chú ý**). Chưa có chứng chỉ thì tick từng môn Tiếng Anh cơ sở đã qua | Các môn chưa qua vẫn được xếp vào kế hoạch |
| **Giáo dục thể chất** | Tick **Lý luận TDTT** (bắt buộc) và các học phần tự chọn đã qua; bộ đếm "tự chọn x/4" | Lý luận TDTT được xếp vào kế hoạch; thiếu học phần tự chọn thì hiện dòng chú ý (ở đây, ở Lộ trình và ở trang Thời khóa biểu), có **Bỏ qua chú ý** |

**Bỏ qua chú ý** chỉ ẩn trên trình duyệt đang dùng; số môn còn thiếu thay đổi thì chú ý hiện lại.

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

## 8. Kế hoạch học tập

Menu **Kế hoạch học tập**. Đầu trang có dòng **Kỳ hiện tại · số môn đang học** (đổi ở trang Kết quả học tập) và 3 tab: **Lộ trình học tập**, **Dự báo**, **Mục tiêu CPA**.

Mọi con số ở trang này là **ước tính** từ điểm bạn đã nhập, không phải kết quả chính thức. Phần dùng mô hình học máy (nhãn độ khó, dự báo, xác suất) học trên dữ liệu **GIẢ LẬP**.

Ô **Tôi đang bị cảnh cáo học vụ**: tích nếu đúng. Kỳ tới chỉ được đăng ký **8–14 tín chỉ** (bình thường **12–24**); áp cho cả lộ trình và mục tiêu CPA.

### 8.1. Lộ trình học tập

Xếp các môn còn thiếu vào từng kỳ đến khi tốt nghiệp, tôn trọng môn tiên quyết, kỳ mở môn và số tín chỉ cho phép.

1. **Kịch bản:**

   | Kịch bản | Khác biệt |
   |---|---|
   | Tùy chỉnh / Giãn tải | Học đúng kỳ khuyến nghị (không học vượt) |
   | Ra trường sớm | Được học vượt môn kỳ sau |
   | Nâng CPA | Kỳ hè xếp học cải thiện môn dưới B (cần chọn số tín chỉ kỳ hè > 0) |

2. **Tín chỉ mỗi kỳ** (12–24) và **Kỳ hè** (0–8, 0 = không học hè). Muốn một kỳ học ít/nhiều hơn: sửa ô **tối đa** ngay trên thẻ của kỳ đó.
3. **Bắt đầu từ**: mặc định là **kỳ chính ngay sau kỳ gần nhất bạn có điểm hoặc đang học** (tính cả kỳ hè: có điểm kỳ hè thì bắt đầu từ học kỳ 1 năm sau). Chưa nhập gì thì theo kỳ hiện tại.
4. **Mô đun chuyên sâu**, **Tốt nghiệp** (Đồ án tốt nghiệp + Thực tập, hoặc Đồ án nghiên cứu), **Môn bổ trợ** (chọn đủ 3). Chưa chọn thì có dòng nhắc màu vàng.
5. **Muốn tốt nghiệp sau** 3 – 6 năm: hệ thống báo **kịp hay không**, cần học bao nhiêu tín chỉ mỗi kỳ, có cần ra trường sớm / học hè. Bấm **Áp dụng** để dùng ngay.
6. **CPA mục tiêu khi ra trường** (không bắt buộc, cần chọn số năm trước): hệ thống kiểm tra **cả hai** điều kiện:
   - ✓ **Khả thi**: kịp tín chỉ và đạt được CPA (nếu phải học cải thiện thì ghi ít nhất bao nhiêu tín chỉ, môn nào);
   - ✗ **Bất khả thi trong N năm — cần tăng số năm: ít nhất M năm**, kèm nút **Đổi thành M năm**;
   - ✗ **Bất khả thi** dù học cải thiện hết: tăng số năm cũng không giúp, nên hạ mục tiêu;
   - dòng nhỏ: **khả năng đạt** theo mô hình dự báo (%), nếu học tiếp các môn như dự báo.
7. **Lộ trình dự kiến** tự tính lại khi đổi lựa chọn: mỗi kỳ một thẻ gồm các môn, số tín chỉ, nhãn **Học vượt**, **Lớp trái kỳ**, **Học lại F**, **Cải thiện**, **Không tính CPA**, **Tốt nghiệp**, và **nhãn độ khó** từng môn (Rất dễ → Rất khó, màu xanh → đỏ; "Vừa?" = môn chưa đủ dữ liệu). Đầu mỗi thẻ kỳ có nhận xét **An toàn**, **Quá sức** (dồn nhiều môn khó) hoặc **Quá dễ — môn khó dồn về sau**. Giáo dục quốc phòng chưa qua nằm ở kỳ hè gần nhất.
8. Bấm **Lưu kế hoạch** (tối đa 10 kế hoạch). Bảng **Kế hoạch đã lưu**: **Xem** (mỗi môn có trạng thái Đã qua / Bị F / Đang học theo điểm mới nhất; môn điều kiện đã tick hiện Đã qua), **Chốt** (kế hoạch chính, dùng để gợi ý môn khi xếp thời khóa biểu), **Xóa**.

### 8.2. Dự báo

Mô hình hồi quy đoán **điểm từng môn còn phải học** từ điểm các môn bạn đã có.

- Khối đỏ: **CPA hiện tại → CPA dự kiến khi ra trường**, **khoảng 80%** (CPA cuối nằm trong khoảng này với xác suất 80%, theo 2.000 lần mô phỏng), xếp loại dự kiến, số môn có nguy cơ F.
- Bảng: mỗi môn có kỳ khuyến nghị, tín chỉ, nhãn độ khó, **điểm dự báo** (kèm điểm chữ) và **khoảng** ± sai số trung bình của mô hình. **Dòng đỏ**: cận dưới đã dưới ngưỡng qua môn, nên dành thêm thời gian.
- Môn tự chọn chưa chọn (ví dụ chưa chọn mô đun) không dự báo được: có dòng báo còn bao nhiêu tín chỉ.
- Cần nhập điểm ít nhất 1 môn. Quản trị viên chưa huấn luyện mô hình thì hiện "Chưa có mô hình".

### 8.3. Mục tiêu CPA

Bạn chỉ cần chọn **CPA muốn đạt** (gõ số hoặc bấm nhanh Xuất sắc / Giỏi / Khá / Trung bình), **tín chỉ tối đa kỳ tới**, và **mức điểm cao nhất bạn nghĩ mình đạt** được mỗi môn (A, B+, B, C+, C; mặc định B+). Hệ thống trả lời:

| Phần | Nội dung |
|---|---|
| **Khả năng đạt** | Xác suất (%) đạt CPA mục tiêu khi ra trường theo mô hình dự báo, nếu học tiếp như dự báo (không học cải thiện) |
| **Kế hoạch kỳ tới** | Học môn mới nào, học lại môn F nào, học cải thiện môn nào, **mỗi môn cần đạt bao nhiêu** (môn khó được hạ điểm cần đạt trước); CPA sau kỳ |
| So sánh | Học cải thiện 0 / 1 / 2 / 3 môn thì mức cần đạt chung là bao nhiêu |
| Tính đến khi tốt nghiệp | Các môn còn lại cần trung bình bao nhiêu |
| Chỉ học cải thiện | Học lại môn nào, lên mức nào để đạt ngay (chọn cách học lại **ít tín chỉ nhất**) |
| Môn nào học lại thì CPA tăng nhiều nhất | Bảng xếp hạng |
| Theo xếp loại tốt nghiệp | Muốn Xuất sắc / Giỏi / Khá / Trung bình thì các môn còn lại cần trung bình bao nhiêu, có đạt được không |

Có cảnh báo đỏ nếu tín chỉ từng bị F vượt 5% tổng tín chỉ (bị **hạ một bậc** xếp loại tốt nghiệp).

---

## 9. Thời khóa biểu

Menu **Thời khóa biểu** (trước nằm trong Kế hoạch học tập). Chưa đủ học phần Giáo dục thể chất thì đầu trang có dòng nhắc (bấm **Bỏ qua chú ý** để ẩn).

Xếp lớp cho kỳ đăng ký từ **file thời khóa biểu của trường**.

1. **Tải file**: chọn file TKB trường công bố (`.xlsx` hoặc `.csv`, tối đa 10 MB) → **Đọc file** (vài giây). Máy chủ **không lưu file**; danh sách lớp được **nhớ trên trình duyệt bạn đang dùng**, lần sau mở trang có sẵn (ghi rõ file tải lúc nào), kèm các môn và lớp bạn đã chọn. Phải tải lại khi: đổi máy hoặc đổi trình duyệt (mỗi nơi một lần), trường có file mới, xóa dữ liệu trình duyệt, dùng tab ẩn danh. Hệ thống báo kỳ của file và số lớp của các môn trong chương trình của bạn (bỏ lớp đã hủy, lớp của chương trình khác).
2. **Môn muốn học**: điền sẵn môn đang học ở kỳ đó và môn của kỳ đó trong **kế hoạch đã chốt**. Gõ mã môn để thêm (tối đa 15 môn), bấm **×** để bỏ. Môn không có lớp trong file được báo riêng (kỳ này không mở).
3. Mỗi môn chọn **lớp**: để hệ thống xếp, hoặc chọn đúng lớp (danh sách ghi lịch học, sĩ số, "đầy"). Môn có **thí nghiệm** có thêm ô **lớp thí nghiệm**: trường chỉ cho đăng ký khi có **đủ lớp lý thuyết/bài tập và lớp thí nghiệm cùng mã môn**, nên hệ thống luôn xếp đủ cả hai; không xếp được một phần thì bỏ cả môn.
4. **Giờ bận** (đi làm thêm…): **+ Thêm giờ bận** → chọn thứ, từ giờ – đến giờ, ghi chú. Hệ thống **không bao giờ** xếp lớp vào giờ bận. Giờ bận được lưu lại cho lần sau.
5. **Ngày muốn nghỉ**: tích các thứ muốn nghỉ. Hệ thống **ưu tiên** né; không né được thì vẫn đưa phương án và báo.
6. Bấm **Xếp thời khóa biểu** → tối đa **5 phương án**, xếp từ tốt đến kém (ít môn bị bỏ, ít học vào ngày muốn nghỉ, ít lớp đầy, ít ngày lên trường, ít buổi tối, ít giờ trống). Mỗi phương án có:
   - dòng nhắc: môn không xếp được, lớp đã đủ sĩ số, số ngày lên trường, số buổi tối, giờ trống;
   - **bảng tuần**: mỗi thứ một cột, mỗi buổi học là một ô màu theo môn (di chuột để xem chi tiết, tuần học); giờ bận là ô gạch xám; ngày muốn nghỉ tô hồng;
   - **bảng lớp**: môn, mã lớp ("tự chọn" nếu bạn chọn), lớp cùng giờ có thể đổi, lịch học, tuần, sĩ số.
7. Ưng phương án nào: bấm **Lưu phương án n**. Mỗi kỳ lưu **một** thời khóa biểu; lưu lại sẽ thay bản cũ.

**Đã đăng ký xong kỳ này (không cần xếp):** sau bước 1, ở bước 2 chọn **đúng lớp đang học** cho từng môn (lớp thí nghiệm nếu có; chọn lớp bài tập "kèm" lớp lý thuyết thì lớp lý thuyết tự được thêm) rồi bấm **Lưu làm TKB đang học (không xếp)**. Thời khóa biểu lưu cho kỳ của file, hiện ở **Tổng quan**, và các môn tự thành **môn đang học** (môn đã có điểm kỳ đó giữ nguyên điểm; lưu lại mà bỏ môn nào thì môn đó hết "đang học" nếu chưa có điểm).

**Thời khóa biểu đã lưu** hiện ở đầu trang mỗi lần mở (chọn kỳ, xem bảng tuần, **Xóa**), không cần tải lại file.

**Trường cập nhật file thời khóa biểu** (đổi giờ, hủy lớp): tải file mới và bấm **Đọc file**. Hệ thống báo lớp nào **còn nguyên**, **đổi lịch**, **không còn trong file**, và chọn sẵn các lớp còn để bạn xếp lại rồi lưu.

Sĩ số trong file là số lúc trường xuất file; hãy kiểm tra lại trên trang đăng ký của trường trước khi đăng ký.

---

## 10. Đánh giá ứng dụng

Menu **Đánh giá**.

### Xem đánh giá

- Khung **Tổng hợp**: số sao trung bình, số đánh giá, số lượng từng mức 1–5 sao.
- Khung **Các đánh giá**: mới nhất trước. Mỗi đánh giá có **tên đăng nhập** người viết (không hiện email, mã số sinh viên), số sao, ngày viết ("đã sửa" nếu có sửa), nội dung, và **câu trả lời của quản trị viên** nếu có.

### Viết, sửa, xóa đánh giá của bạn (sinh viên)

1. Ở khung **Viết đánh giá**: bấm chọn số sao (1–5), viết nhận xét (tối đa 1000 ký tự, có bộ đếm).
2. Bấm **Gửi đánh giá**.
3. Mỗi tài khoản chỉ có **một** đánh giá. Muốn đổi: sửa số sao / nội dung → **Cập nhật đánh giá**.
4. Muốn bỏ: **Xóa đánh giá** → xác nhận.

Nếu quản trị viên **ẩn** đánh giá của bạn (ví dụ nội dung không phù hợp), khung của bạn hiện thông báo đỏ "đang bị quản trị viên ẩn"; người khác không thấy đánh giá đó. Sửa lại nội dung không tự làm nó hiện lại; quản trị viên quyết định.

**Lỗi thường gặp:** chưa chọn số sao hoặc nhận xét để trống / toàn dấu cách → không gửi được.

---

## 11. Quản trị (chỉ tài khoản quản trị)

Tài khoản quản trị đầu tiên do người vận hành tạo bằng lệnh; sau đó quản trị viên tạo thêm được trên web (không đăng ký trên web được). Đăng nhập xong vào thẳng trang **Quản trị**.

Quản trị viên **không xem được điểm** của từng sinh viên; mọi số liệu là tổng hợp, không kèm tên.

### Số liệu

| Phần | Nội dung |
|---|---|
| 6 thẻ số | Tài khoản sinh viên, đang hoạt động, bị khóa, đăng ký 7 ngày qua, sinh viên đã nhập điểm, lượt điểm đã nhập |
| Phân bố CPA theo xếp loại | Số sinh viên ở mỗi mức Xuất sắc (≥ 3.6), Giỏi (≥ 3.2), Khá (≥ 2.5), Trung bình (≥ 2.0), Dưới mức tốt nghiệp |
| Thống kê theo môn | Mỗi môn: số sinh viên, điểm trung bình, tỷ lệ trượt (tính trên lượt học; học lại tính thêm lượt) |

**Ngưỡng 5 người:** phân bố CPA chỉ hiện khi có ít nhất 5 sinh viên có CPA; môn chỉ hiện khi có ít nhất 5 sinh viên. Nhóm nhỏ hơn thì nhìn số liệu là đoán được điểm của từng người, nên hệ thống không hiện.

### Quản lý tài khoản

1. Bảng **Tài khoản**: tên đăng nhập, vai trò, MSSV, email, ngày tạo, trạng thái.
2. Tìm: gõ vào ô tìm (tên đăng nhập, MSSV hoặc email).
3. **Khóa** một tài khoản sinh viên → xác nhận. Người đó bị đăng xuất ở lần thao tác tiếp theo và không đăng nhập được ("Tài khoản đã bị khóa"). Dữ liệu (điểm, đánh giá) vẫn giữ nguyên.
4. **Mở khóa** để cho dùng lại.

Không khóa được tài khoản quản trị (kể cả chính mình) trên web.

**Tạo tài khoản**: bấm **+ Tạo tài khoản** trong thẻ Tài khoản, chọn vai trò:

- **Sinh viên**: MSSV, khóa (K70 trở đi tự dùng chương trình đào tạo mới), họ đệm, tên, tên đăng nhập, mật khẩu ban đầu (≥ 8 ký tự), email (không bắt buộc, dùng để lấy lại mật khẩu).
- **Quản trị**: chỉ tên đăng nhập, mật khẩu, email.

Không cần mã xác thực email. Trùng tên đăng nhập / email / MSSV đã có tài khoản thì báo lỗi, không tạo gì. Tài khoản không có email thì không tự lấy lại mật khẩu được.

### Mô hình học máy

Thẻ **Mô hình học máy**: dữ liệu đang có (sinh viên GIẢ LẬP và sinh viên thật, số điểm), chỉ số 2 mô hình (độ khó môn: silhouette, 5 mức; dự đoán điểm: MAE, RMSE, hệ số).

Bấm **Train lại** → xác nhận: hệ thống học lại cả hai mô hình trên dữ liệu đang có (không sinh lại dữ liệu giả lập), chạy nền, trang tự cập nhật tiến độ; có **Nhật ký lần train gần nhất**. Trong lúc chạy web vẫn dùng mô hình cũ; lỗi giữa chừng thì giữ mô hình cũ. Nên bấm lại khi sinh viên thật đã nhập thêm nhiều điểm.

### Kiểm duyệt đánh giá

Ở trang **Đánh giá**, quản trị viên thấy **tất cả** đánh giá, kể cả đã ẩn (hiện mờ, nhãn "Đã ẩn"). Mỗi đánh giá có:

- **Trả lời / Sửa trả lời**: viết câu trả lời → **Lưu trả lời**. Câu trả lời hiện công khai dưới đánh giá. Để trống rồi Lưu = gỡ câu trả lời.
- **Ẩn**: người khác không thấy đánh giá đó nữa, và nó không được tính vào số sao trung bình. Không bị xóa.
- **Hiện lại**: bỏ ẩn.

Quản trị viên không viết đánh giá.

---

## 12. Câu hỏi thường gặp

**Có cần mật khẩu tài khoản trường không?** Không. Hệ thống không bao giờ hỏi và không kết nối với tài khoản trường; điểm do sinh viên tự nhập.

**Ai xem được điểm của tôi?** Chỉ chính bạn (khi đã đăng nhập). Quản trị viên cũng không xem được; họ chỉ thấy số liệu tổng hợp của từ 5 người trở lên.

**Đánh giá của tôi có lộ email không?** Không. Đánh giá chỉ hiện tên đăng nhập.

**CPA ở đây khác trên trang trường?** Kiểm tra: đã nhập đủ môn chưa; điểm hệ 10 đúng chưa; môn học lại đã nhập đủ các lần chưa. Hệ thống không tính GDTC, GDQP, ngoại ngữ vào CPA.

**Lộ trình có chắc đúng không?** Lộ trình theo kỳ khuyến nghị của chương trình (kỳ lẻ học ở học kỳ 1, kỳ chẵn ở học kỳ 2) và điều kiện tiên quyết; lớp thực tế từng kỳ có thể khác. Khi có file thời khóa biểu của kỳ, dùng trang **Thời khóa biểu** để xếp lớp thật.

**Dự báo điểm, độ khó môn có tin được không?** Mô hình học trên **dữ liệu giả lập** (600 sinh viên do nhóm sinh ra, hiệu chỉnh theo khảo sát 37 sinh viên), sai số trung bình khoảng 0,66 điểm hệ 10. Chỉ để tham khảo. Khi có nhiều điểm thật, quản trị viên bấm **Train lại**.

**Tôi K70, chương trình có khác không?** Có. Khóa 70 trở đi dùng chương trình đào tạo ET1 mới (132 tín chỉ, một số mã môn thay đổi); hệ thống tự chọn theo khóa lúc đăng ký.

**File thời khóa biểu có bị lưu lại không?** Máy chủ không lưu file, chỉ lưu các lớp trong phương án bạn bấm **Lưu**. Danh sách lớp đọc từ file được nhớ trên trình duyệt của bạn để lần sau khỏi tải lại; tài khoản khác dùng chung máy không thấy.

**Sao điện thoại vẫn bắt tải file dù máy tính đã tải?** Danh sách lớp nhớ riêng trên từng trình duyệt. Tải một lần trên điện thoại là được. Thời khóa biểu **đã lưu** thì máy nào đăng nhập cũng thấy.

**Bấm Đọc file báo lỗi lạ (ví dụ "file: Field required")?** Trình duyệt đang dùng bản cũ của trang. Bấm **Ctrl + F5** để tải lại hoàn toàn rồi thử lại.

**Mật khẩu được lưu thế nào?** Mật khẩu được mã hóa một chiều (bcrypt) trước khi lưu; ngay cả người quản trị cũng không đọc được.
