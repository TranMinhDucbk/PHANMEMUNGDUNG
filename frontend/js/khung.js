/* khung.js — phần dùng chung của các trang SAU khi đăng nhập:
   thanh điều hướng (Tổng quan / Kết quả học tập / ...), tên người dùng, nút Đăng xuất.
   Mỗi trang chỉ cần <header class="dau-trang" id="dau-trang"></header> và gọi veKhung("tong-quan"). */

const CAC_TRANG = [
  { ma: "tong-quan", ten: "Tổng quan", duong_dan: "/tong-quan.html" },
  { ma: "ket-qua", ten: "Kết quả học tập", duong_dan: "/ket-qua.html" },
  { ma: "ke-hoach", ten: "Kế hoạch học tập", duong_dan: null },          // chặng 5
];

/* Vẽ thanh điều hướng, hỏi backend "tôi là ai", trả về thông tin tài khoản. */
async function veKhung(trangHienTai) {
  yeuCauDangNhap();
  const dau = document.getElementById("dau-trang");
  dau.innerHTML = `
    <a class="thuong-hieu" href="/">
      <img class="logo" src="/assets/logo-hust.webp" alt="Logo Đại học Bách khoa Hà Nội">
      <div><div class="ten-app">HỌC TẬP</div><div class="ten-app-phu">ACADEMIC WORKSPACE</div></div>
    </a>
    <nav class="menu" id="menu"></nav>
    <div class="nguoi-dung">
      <span id="ten-nguoi-dung"></span>
      <button class="nut-phu" id="nut-dang-xuat">Đăng xuất</button>
    </div>`;
  // innerHTML ở trên chỉ chứa chữ cố định do mình viết; chữ từ máy chủ luôn đi qua textContent.

  const menu = document.getElementById("menu");
  for (const t of CAC_TRANG) {
    const muc = document.createElement(t.duong_dan ? "a" : "span");
    muc.textContent = t.ten;
    muc.className = "muc-menu" + (t.ma === trangHienTai ? " dang-chon" : "") + (t.duong_dan ? "" : " sap-co");
    if (t.duong_dan) muc.href = t.duong_dan;
    else muc.title = "Sắp có";
    menu.appendChild(muc);
  }
  document.getElementById("nut-dang-xuat").addEventListener("click", dangXuat);

  const toi = await goiApi("/api/auth/toi");
  document.getElementById("ten-nguoi-dung").textContent = toi.ten_dang_nhap;
  return toi;
}

/* "20241" → "HK1 2024–2025";  "20243" → "Hè 2024–2025" */
function tenHocKy(ma) {
  const nam = Number(ma.slice(0, 4));
  const ky = ma.slice(4);
  return `${ky === "3" ? "Hè" : "HK" + ky} ${nam}–${nam + 1}`;
}

/* 3.1 → "3.10" ; null → "—" */
function dinhDang(so, chuSo = 2) {
  return so === null || so === undefined ? "—" : Number(so).toFixed(chuSo);
}
