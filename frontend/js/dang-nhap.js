/* Trang đăng nhập: gửi tên + mật khẩu, nhận token, lưu lại, chuyển trang. */
const form = document.getElementById("form-dang-nhap");
const oThongBao = document.getElementById("thong-bao");
const nut = form.querySelector("button[type=submit]");

// Đã đăng nhập rồi thì vào thẳng trang tổng quan
if (layToken()) location.href = "/tong-quan.html";

// Bị đưa về đây vì token hết hạn
if (new URLSearchParams(location.search).has("het-han")) {
  hienThongBao(oThongBao, "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.");
}
// Vừa đặt lại mật khẩu xong
if (new URLSearchParams(location.search).has("dat-lai")) {
  hienThongBao(oThongBao, "Đã đặt lại mật khẩu. Hãy đăng nhập bằng mật khẩu mới.", "ok");
}

form.addEventListener("submit", async (suKien) => {
  suKien.preventDefault();                 // chặn trình duyệt tự tải lại trang
  anThongBao(oThongBao);
  nut.disabled = true;
  nut.textContent = "Đang đăng nhập...";

  try {
    const ketQua = await goiApi("/api/auth/dang-nhap", {
      method: "POST",
      form: {
        username: form.username.value.trim(),
        password: form.password.value,
      },
    });
    luuToken(ketQua.access_token);
    location.href = "/tong-quan.html";
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
    nut.disabled = false;
    nut.textContent = "Đăng nhập →";
  }
});
