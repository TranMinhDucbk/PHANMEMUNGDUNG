/* Trang quản trị: thẻ số liệu, phân bố CPA, thống kê môn (đều tổng hợp, không kèm tên),
   danh sách tài khoản + khóa/mở + tạo tài khoản; mô hình ML + nút Train lại (chặng 6 bước 6d). Chỉ admin (sinh viên vào sẽ bị chuyển về Tổng quan). */
const oThongBao = document.getElementById("thong-bao");
let toi = null;

(async () => {
  try {
    toi = await veKhung("quan-tri", "admin");
    await Promise.all([taiThongKe(), taiTaiKhoan(), taiMl()]);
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


// ---------- Mô hình ML (chặng 6 bước 6d) ----------
let henMl = null;
const TEN_MUC_ML = { 1: "Rất dễ", 2: "Dễ", 3: "Vừa", 4: "Khó", 5: "Rất khó" };

function ngayGio(x) {
  return x ? new Date(x).toLocaleString("vi-VN") : "—";
}

function theMoHinh(mh) {
  const the = document.createElement("section");
  the.className = "the the-mo-hinh";
  const ten = document.createElement("div");
  ten.className = "the-ten";
  ten.textContent = mh.loai === "du_doan_diem" ? "Dự đoán điểm (hồi quy)" : "Độ khó môn (phân cụm)";
  const phu = document.createElement("div");
  phu.className = "phu";
  phu.textContent = `${mh.thuat_toan} · train lúc ${ngayGio(mh.ngay_huan_luyen)}`;
  const bang = document.createElement("table");
  bang.className = "bang";
  const dong = (a, b) => { const r = bang.insertRow(); r.insertCell().textContent = a; r.insertCell().textContent = b ?? "—"; };
  const cs = mh.chi_so;
  if (mh.loai === "du_doan_diem") {
    dong("MAE (sai số tuyệt đối TB, điểm hệ 10)", cs.mae);
    dong("RMSE", cs.rmse);
    dong("Lệch chung mỗi sinh viên", cs.do_lech_sv);
    dong("Lệch riêng mỗi môn", cs.do_lech_mon);
    for (const [k, v] of Object.entries(mh.he_so || {})) dong(`Hệ số ${k}`, v);
  } else {
    dong("Silhouette (−1…1, cao = cụm tách rõ)", cs.silhouette);
    dong("Spearman so với khảo sát", cs.spearman_khao_sat);
    for (const c of mh.cum || []) {
      dong(`Mức ${c.muc} ${TEN_MUC_ML[c.muc]}`, `${c.so_mon} môn · điểm TB ${c.diem_tb.toFixed(2)} · A ${(100 * c.ti_le_a).toFixed(0)}%`);
    }
  }
  the.append(ten, phu, bang);
  return the;
}

async function taiMl() {
  let d;
  try {
    d = await goiApi("/api/admin/ml");
  } catch (loi) {
    hienThongBao(document.getElementById("ml-trang-thai"), loi.message);
    return;
  }
  const dl = d.du_lieu;
  document.getElementById("ml-du-lieu").textContent =
    `Dữ liệu: ${dl.sv_gia_lap} sinh viên GIẢ LẬP (${dl.lan_hoc_gia_lap} điểm) + ${dl.sv_that} sinh viên thật (${dl.lan_hoc_that} điểm).`;
  const luoi = document.getElementById("ml-cac-mo-hinh");
  luoi.replaceChildren(...d.mo_hinh.map(theMoHinh));
  if (!d.mo_hinh.length) {
    const p = document.createElement("p");
    p.className = "phu";
    p.textContent = "Chưa có mô hình nào. Bấm Train lại (cần có dữ liệu điểm trong database).";
    luoi.appendChild(p);
  }
  veTrangThaiMl(d.trang_thai);
}

function veTrangThaiMl(tt) {
  const o = document.getElementById("ml-trang-thai");
  const nut = document.getElementById("nut-train-lai");
  nut.disabled = tt.dang_chay;
  nut.textContent = tt.dang_chay ? "Đang train…" : "Train lại";
  if (tt.dang_chay) {
    hienThongBao(o, `Đang train lại (bắt đầu ${ngayGio(tt.bat_dau)})…`, "ok");
  } else if (tt.loi) {
    hienThongBao(o, `Train lại lỗi, giữ mô hình cũ: ${tt.loi}`);
  } else if (tt.ket_thuc) {
    hienThongBao(o, `Đã train lại xong trong ${tt.giay} giây (${ngayGio(tt.ket_thuc)}).`, "ok");
  } else {
    anThongBao(o);
  }
  const khung = document.getElementById("ml-nhat-ky-khung");
  khung.hidden = !tt.nhat_ky.length;
  document.getElementById("ml-nhat-ky").textContent = tt.nhat_ky.join("\n");
  clearTimeout(henMl);
  if (tt.dang_chay) henMl = setTimeout(taiMl, 3000);       // hỏi lại tới khi xong
}

document.getElementById("nut-train-lai").addEventListener("click", async () => {
  if (!confirm("Train lại 2 mô hình trên dữ liệu đang có? Trong lúc chạy, web vẫn dùng mô hình cũ.")) return;
  try {
    veTrangThaiMl(await goiApi("/api/admin/ml/train-lai", { method: "POST" }));
  } catch (loi) {
    hienThongBao(document.getElementById("ml-trang-thai"), loi.message);
  }
});
