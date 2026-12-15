/* Trang quản trị: thẻ số liệu, phân bố CPA, thống kê môn (đều tổng hợp, không kèm tên),
   danh sách tài khoản + khóa/mở + tạo tài khoản. Chỉ admin (sinh viên vào sẽ bị chuyển về Tổng quan). */
const oThongBao = document.getElementById("thong-bao");
let toi = null;

(async () => {
  try {
    toi = await veKhung("quan-tri", "admin");
    await Promise.all([taiThongKe(), taiTaiKhoan()]);
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
})();

// ---------- Thống kê ----------
async function taiThongKe() {
  const tk = await goiApi("/api/admin/thong-ke");

  const the = [
    ["Tài khoản sinh viên", tk.tai_khoan.sinh_vien],
    ["Đang hoạt động", tk.tai_khoan.dang_hoat_dong],
    ["Bị khóa", tk.tai_khoan.bi_khoa],
    ["Đăng ký 7 ngày qua", tk.tai_khoan.dang_ky_7_ngay],
    ["Sinh viên đã nhập điểm", tk.nhap_diem.so_sinh_vien],
    ["Lượt điểm đã nhập", tk.nhap_diem.so_luot_diem],
  ];
  const luoi = document.getElementById("luoi-so");
  luoi.replaceChildren();
  for (const [ten, so] of the) {
    const o = document.createElement("div");
    o.className = "o-so";
    const s = document.createElement("div");
    s.className = "o-so-gia-tri";
    s.textContent = so;
    const t = document.createElement("div");
    t.className = "phu";
    t.textContent = ten;
    o.append(s, t);
    luoi.appendChild(o);
  }

  // Phân bố CPA: thanh ngang, mỗi mức một thanh, số ở đầu thanh
  const ghiChuCpa = document.getElementById("ghi-chu-cpa");
  const khung = document.getElementById("phan-bo-cpa");
  khung.replaceChildren();
  if (tk.phan_bo_cpa === null) {
    ghiChuCpa.textContent = `Mới có ${tk.so_sinh_vien_co_cpa} sinh viên có CPA. Cần ít nhất ${tk.nguong_an_danh} người mới hiện phân bố (tránh đoán ra CPA của từng người).`;
  } else {
    ghiChuCpa.textContent = `${tk.so_sinh_vien_co_cpa} sinh viên có CPA.`;
    const lonNhat = Math.max(1, ...tk.phan_bo_cpa.map(m => m.so_sinh_vien));
    for (const m of tk.phan_bo_cpa) {
      const dong = document.createElement("div");
      dong.className = "dong-thanh rong";
      const nhan = document.createElement("span");
      nhan.textContent = m.tu_cpa > 0 ? `${m.muc} (≥ ${m.tu_cpa.toFixed(1)})` : m.muc;
      const ray = document.createElement("div");
      ray.className = "ray";
      const thanh = document.createElement("div");
      thanh.className = "thanh";
      thanh.style.width = `${(100 * m.so_sinh_vien) / lonNhat}%`;
      ray.appendChild(thanh);
      const so = document.createElement("span");
      so.className = "so";
      so.textContent = m.so_sinh_vien;
      dong.append(nhan, ray, so);
      khung.appendChild(dong);
    }
  }

  // Thống kê môn
  const ghiChuMon = document.getElementById("ghi-chu-mon");
  const bang = document.getElementById("bang-mon");
  const tbody = bang.querySelector("tbody");
  tbody.replaceChildren();
  ghiChuMon.textContent = `Chỉ hiện môn có từ ${tk.nguong_an_danh} sinh viên trở lên. Điểm TB và tỷ lệ trượt tính trên lượt học (học lại tính thêm lượt).`;
  bang.hidden = tk.mon.length === 0;
  if (tk.mon.length === 0) ghiChuMon.textContent += " Hiện chưa có môn nào đủ số người.";
  for (const m of tk.mon) {
    const dong = tbody.insertRow();
    dong.insertCell().textContent = `${m.ma_hp} · ${m.ten_hp}`;
    dong.insertCell().textContent = m.so_sinh_vien;
    dong.insertCell().textContent = m.diem_tb.toFixed(2);
    dong.insertCell().textContent = `${m.ti_le_truot.toFixed(1)}%`;
  }
}

// ---------- Tài khoản ----------
async function taiTaiKhoan(tim = "") {
  const ds = await goiApi("/api/admin/tai-khoan" + (tim ? `?tim=${encodeURIComponent(tim)}` : ""));
  const tbody = document.querySelector("#bang-tai-khoan tbody");
  tbody.replaceChildren();
  for (const tk of ds) {
    const dong = tbody.insertRow();
    dong.insertCell().textContent = tk.ten_dang_nhap;
    dong.insertCell().textContent = tk.vai_tro === "admin" ? "Quản trị" : "Sinh viên";
    dong.insertCell().textContent = tk.mssv || "—";
    dong.insertCell().textContent = tk.email || "—";
    dong.insertCell().textContent = ngayGio(tk.ngay_tao);
    const trangThai = dong.insertCell();
    const nhan = document.createElement("span");
    nhan.className = tk.dang_hoat_dong ? "nhan-ok" : "nhan-an";
    nhan.textContent = tk.dang_hoat_dong ? "Hoạt động" : "Bị khóa";
    trangThai.appendChild(nhan);

    const oNut = dong.insertCell();
    // Không có nút cho tài khoản quản trị (backend cũng chặn)
    if (tk.vai_tro === "user") {
      const nut = document.createElement("button");
      nut.className = "nut-phu";
      nut.textContent = tk.dang_hoat_dong ? "Khóa" : "Mở khóa";
      nut.addEventListener("click", () => doiTrangThai(tk));
      oNut.appendChild(nut);
    }
  }
}

async function doiTrangThai(tk) {
  const khoa = tk.dang_hoat_dong;
  if (khoa && !confirm(`Khóa tài khoản "${tk.ten_dang_nhap}"? Người này sẽ không đăng nhập được cho tới khi mở lại.`)) return;
  try {
    await goiApi(`/api/admin/tai-khoan/${tk.ma_tai_khoan}`, { method: "PATCH", json: { dang_hoat_dong: !khoa } });
    hienThongBao(oThongBao, `${khoa ? "Đã khóa" : "Đã mở khóa"} tài khoản ${tk.ten_dang_nhap}.`, "ok");
    await Promise.all([taiThongKe(), taiTaiKhoan(document.getElementById("tim").value.trim())]);
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
}

// Tìm kiếm: chờ người dùng ngừng gõ 300ms rồi mới gọi API (không gọi sau mỗi phím)
let henTim;
document.getElementById("tim").addEventListener("input", (e) => {
  clearTimeout(henTim);
  henTim = setTimeout(() => taiTaiKhoan(e.target.value.trim()).catch(l => hienThongBao(oThongBao, l.message)), 300);
});

// ---------- Tạo tài khoản (sinh viên hoặc quản trị, không cần mã email) ----------
const formTao = document.getElementById("form-tao");
const oTaoThongBao = document.getElementById("thong-bao-tao");
const khungSinhVien = document.getElementById("truong-sinh-vien");

function capNhatTruongTheoVaiTro() {
  const laSinhVien = formTao.vai_tro.value === "user";
  khungSinhVien.hidden = !laSinhVien;
  // Ô bị ẩn không được "required", nếu không trình duyệt không cho gửi form
  for (const o of khungSinhVien.querySelectorAll("input")) o.required = laSinhVien;
}
formTao.vai_tro.addEventListener("change", capNhatTruongTheoVaiTro);
capNhatTruongTheoVaiTro();

formTao.addEventListener("submit", async (e) => {
  e.preventDefault();
  anThongBao(oTaoThongBao);
  const f = formTao;
  const laSinhVien = f.vai_tro.value === "user";
  const duLieu = {
    vai_tro: f.vai_tro.value,
    ten_dang_nhap: f.ten_dang_nhap.value.trim(),
    mat_khau: f.mat_khau.value,
    email: f.email.value.trim() || null,
  };
  if (laSinhVien) {
    Object.assign(duLieu, { mssv: f.mssv.value.trim(), ho_dem: f.ho_dem.value.trim(),
                            ten: f.ten.value.trim(), khoa: Number(f.khoa.value) });
  }
  const nut = f.querySelector("button[type=submit]");
  nut.disabled = true;
  try {
    const tk = await goiApi("/api/admin/tai-khoan", { method: "POST", json: duLieu });
    hienThongBao(oThongBao, `Đã tạo tài khoản ${tk.vai_tro === "admin" ? "quản trị" : "sinh viên"} "${tk.ten_dang_nhap}". Hãy gửi mật khẩu ban đầu cho người dùng.`, "ok");
    f.reset();
    capNhatTruongTheoVaiTro();
    document.getElementById("khung-tao").open = false;
    await Promise.all([taiThongKe(), taiTaiKhoan(document.getElementById("tim").value.trim())]);
  } catch (loi) {
    hienThongBao(oTaoThongBao, loi.message);
  } finally {
    nut.disabled = false;
  }
});
