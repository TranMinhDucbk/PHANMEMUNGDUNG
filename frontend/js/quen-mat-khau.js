/* Quên mật khẩu 2 bước: (1) gửi mã → (2) mã + mật khẩu mới → về trang đăng nhập. */
const formGuiMa = document.getElementById("form-gui-ma");
const formDatLai = document.getElementById("form-dat-lai");
const thongBao1 = document.getElementById("thong-bao-1");
const thongBao2 = document.getElementById("thong-bao-2");
const nutGuiLai = document.getElementById("gui-lai");
let emailDaGui = "";

async function guiMa(email) {
  return goiApi("/api/auth/gui-ma", { method: "POST", json: { email, muc_dich: "quen_mat_khau" } });
}

formGuiMa.addEventListener("submit", async (e) => {
  e.preventDefault();
  anThongBao(thongBao1);
  const nut = formGuiMa.querySelector("button[type=submit]");
  nut.disabled = true;
  try {
    emailDaGui = formGuiMa.email.value.trim().toLowerCase();
    const ketQua = await guiMa(emailDaGui);
    // Backend trả cùng một câu dù email có tài khoản hay không (không lộ ai đã đăng ký)
    document.getElementById("loi-nhan").textContent = ketQua.thong_bao;
    document.getElementById("buoc-hien-tai").textContent = "Bước 2 / 2";
    formGuiMa.hidden = true;
    formDatLai.hidden = false;
    document.getElementById("ma").focus();
    demNguoc(nutGuiLai, 60, "Gửi lại mã");
    ghiHanMa();
  } catch (loi) {
    hienThongBao(thongBao1, loi.message);
  } finally {
    nut.disabled = false;
  }
});

document.getElementById("doi-email").addEventListener("click", (e) => {
  e.preventDefault();
  formDatLai.hidden = true;
  formGuiMa.hidden = false;
  document.getElementById("buoc-hien-tai").textContent = "Bước 1 / 2";
});

nutGuiLai.addEventListener("click", async () => {
  anThongBao(thongBao2);
  try {
    await guiMa(emailDaGui);
    hienThongBao(thongBao2, "Đã gửi mã mới. Mã cũ không còn dùng được.", "ok");
    demNguoc(nutGuiLai, 60, "Gửi lại mã");
    ghiHanMa();
  } catch (loi) {
    hienThongBao(thongBao2, loi.message);
  }
});

formDatLai.addEventListener("submit", async (e) => {
  e.preventDefault();
  anThongBao(thongBao2);
  const f = formDatLai;
  if (f.mat_khau_moi.value !== document.getElementById("nhap-lai").value) {
    hienThongBao(thongBao2, "Hai lần nhập mật khẩu không khớp.");
    return;
  }
  const nut = f.querySelector("button[type=submit]");
  nut.disabled = true;
  try {
    await goiApi("/api/auth/dat-lai-mat-khau", {
      method: "POST",
      json: { email: emailDaGui, ma: f.ma.value.trim(), mat_khau_moi: f.mat_khau_moi.value },
    });
    xoaToken();
    location.href = "/dang-nhap.html?dat-lai=1";
  } catch (loi) {
    hienThongBao(thongBao2, loi.message);
    nut.disabled = false;
  }
});
