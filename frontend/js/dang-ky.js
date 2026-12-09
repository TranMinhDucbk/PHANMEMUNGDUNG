/* Đăng ký 2 bước: (1) gửi mã tới email → (2) điền thông tin + mã → tạo tài khoản → tự đăng nhập. */
const formGuiMa = document.getElementById("form-gui-ma");
const formDangKy = document.getElementById("form-dang-ky");
const thongBao1 = document.getElementById("thong-bao-1");
const thongBao2 = document.getElementById("thong-bao-2");
const nutGuiLai = document.getElementById("gui-lai");
let emailDaGui = "";

if (layToken()) location.href = "/tong-quan.html";

async function guiMa(email) {
  return goiApi("/api/auth/gui-ma", { method: "POST", json: { email, muc_dich: "dang_ky" } });
}

function sangBuoc2(email) {
  emailDaGui = email;
  document.getElementById("email-da-gui").textContent = email;   // tự điền, không phải gõ lại
  document.getElementById("buoc-hien-tai").textContent = "Bước 2 / 2";
  formGuiMa.hidden = true;
  formDangKy.hidden = false;
  document.getElementById("ma").focus();
  demNguoc(nutGuiLai, 60, "Gửi lại mã");
  ghiHanMa();
}

// ---- Bước 1 ----
formGuiMa.addEventListener("submit", async (e) => {
  e.preventDefault();
  anThongBao(thongBao1);
  const nut = formGuiMa.querySelector("button[type=submit]");
  nut.disabled = true;
  try {
    const email = formGuiMa.email.value.trim().toLowerCase();
    await guiMa(email);
    sangBuoc2(email);
  } catch (loi) {
    hienThongBao(thongBao1, loi.message);
  } finally {
    nut.disabled = false;
  }
});

document.getElementById("doi-email").addEventListener("click", (e) => {
  e.preventDefault();
  formDangKy.hidden = true;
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

// ---- Bước 2 ----
formDangKy.addEventListener("submit", async (e) => {
  e.preventDefault();
  anThongBao(thongBao2);
  const f = formDangKy;
  if (f.mat_khau.value !== document.getElementById("nhap-lai").value) {
    hienThongBao(thongBao2, "Hai lần nhập mật khẩu không khớp.");
    return;
  }
  const nut = f.querySelector("button[type=submit]");
  nut.disabled = true;
  nut.textContent = "Đang tạo tài khoản...";
  try {
    await goiApi("/api/auth/dang-ky", {
      method: "POST",
      json: {
        email: emailDaGui,
        ma: f.ma.value.trim(),
        mssv: f.mssv.value.trim(),
        ho_dem: f.ho_dem.value.trim(),
        ten: f.ten.value.trim(),
        khoa: Number(f.khoa.value),
        ma_ctdt: "ET1",                      // hiện hệ thống chỉ có CTĐT ET1
        ten_dang_nhap: f.ten_dang_nhap.value.trim(),
        mat_khau: f.mat_khau.value,
      },
    });
    // Tạo xong thì đăng nhập luôn, người dùng không phải gõ lại
    const ketQua = await goiApi("/api/auth/dang-nhap", {
      method: "POST",
      form: { username: f.ten_dang_nhap.value.trim(), password: f.mat_khau.value },
    });
    luuToken(ketQua.access_token);
    location.href = "/tong-quan.html";
  } catch (loi) {
    hienThongBao(thongBao2, loi.message);
    nut.disabled = false;
    nut.textContent = "Tạo tài khoản";
  }
});
