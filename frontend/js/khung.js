/* khung.js — phần dùng chung của các trang SAU khi đăng nhập:
   thanh điều hướng (Tổng quan / Kết quả học tập / ...), tên người dùng, nút Đăng xuất.
   Mỗi trang chỉ cần <header class="dau-trang" id="dau-trang"></header> và gọi veKhung("tong-quan"). */

/* Menu theo vai trò: sinh viên và admin thấy các mục khác nhau.
   (Chỉ để giao diện gọn; quyền thật vẫn do backend kiểm tra.) */
const CAC_TRANG = {
  user: [
    { ma: "tong-quan", ten: "Tổng quan", duong_dan: "/tong-quan.html" },
    { ma: "ket-qua", ten: "Kết quả học tập", duong_dan: "/ket-qua.html" },
    { ma: "ke-hoach", ten: "Kế hoạch học tập", duong_dan: "/ke-hoach.html" },
    { ma: "thoi-khoa-bieu", ten: "Thời khóa biểu", duong_dan: "/thoi-khoa-bieu.html" },
    { ma: "danh-gia", ten: "Đánh giá", duong_dan: "/danh-gia.html" },
  ],
  admin: [
    { ma: "quan-tri", ten: "Quản trị", duong_dan: "/quan-tri.html" },
    { ma: "danh-gia", ten: "Đánh giá", duong_dan: "/danh-gia.html" },
  ],
};
const TRANG_CHU = { user: "/tong-quan.html", admin: "/quan-tri.html" };

/* Vẽ thanh điều hướng, hỏi backend "tôi là ai", trả về thông tin tài khoản.
   chiDanhCho: "user" / "admin" → vai trò khác mở trang này thì chuyển về trang chủ của vai trò đó. */
async function veKhung(trangHienTai, chiDanhCho = null) {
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

  document.getElementById("nut-dang-xuat").addEventListener("click", dangXuat);

  const toi = await goiApi("/api/auth/toi");
  if (chiDanhCho && toi.vai_tro !== chiDanhCho) {
    location.replace(TRANG_CHU[toi.vai_tro]);
    await new Promise(() => {});                     // dừng ở đây, không chạy tiếp code của trang
  }
  document.getElementById("ten-nguoi-dung").textContent = toi.ten_dang_nhap;

  const menu = document.getElementById("menu");
  for (const t of CAC_TRANG[toi.vai_tro]) {
    const muc = document.createElement(t.duong_dan ? "a" : "span");
    muc.textContent = t.ten;
    muc.className = "muc-menu" + (t.ma === trangHienTai ? " dang-chon" : "") + (t.duong_dan ? "" : " sap-co");
    if (t.duong_dan) muc.href = t.duong_dan;
    else muc.title = "Sắp có";
    menu.appendChild(muc);
  }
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

/* Số sao → "★★★★☆" (đọc màn hình: "4 trên 5 sao") */
function veSao(so) {
  const o = document.createElement("span");
  o.className = "sao";
  o.textContent = "★".repeat(so) + "☆".repeat(5 - so);
  o.setAttribute("aria-label", `${so} trên 5 sao`);
  return o;
}

/* Ngày giờ ISO từ máy chủ → "02/12/2026 21:30" theo giờ máy người dùng */
function ngayGio(iso) {
  return new Date(iso).toLocaleString("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric",
                                                 hour: "2-digit", minute: "2-digit" });
}
