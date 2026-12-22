/* Trang Thời khóa biểu (tách khỏi trang Kế hoạch 19/12). Phần chính ở tkb.js; file này chỉ khởi tạo trang
   và nhắc điều kiện Giáo dục thể chất (dieu-kien.js). */
(async () => {
  let toi;
  try {
    toi = await veKhung("thoi-khoa-bieu", "user");
  } catch (loi) {
    hienThongBao(document.getElementById("thong-bao"), loi.message);
    return;
  }
  khoiTaoTkb(toi.ma_tai_khoan);       // tkb.js
  nhacGdtc();                         // dieu-kien.js
})();
