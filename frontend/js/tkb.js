/* Tab "Thời khóa biểu" của trang Kế hoạch học tập.
   1. Tải file TKB của trường → POST /api/tkb/doc-file → giữ danh sách lớp trong biến duLieuTkb.
      Máy chủ không lưu file. Danh sách lớp + lựa chọn lớp được NHỚ TRÊN TRÌNH DUYỆT NÀY (localStorage, theo
      tài khoản): lần sau mở trang tự nạp lại; đổi máy / trình duyệt hoặc trường có file mới thì tải file lại.
   2. Danh sách môn: điền sẵn môn gợi ý (đang học + kế hoạch kỳ đó), gõ mã để thêm; mỗi môn
      "để hệ thống xếp" hoặc tự chọn một lớp.
   3. Giờ bận (lưu database: GET/PUT /api/tkb/gio-ban) + ngày muốn nghỉ (nhớ trên trình duyệt).
   4. Bấm Xếp → lưu giờ bận → POST /api/tkb/xep (chỉ gửi lớp của các môn đã chọn) → vẽ phương án
      thành bảng tuần.
   5. "Lưu phương án này" → PUT /api/tkb/da-luu/{kỳ} (mỗi kỳ 1 TKB, lưu đè). Mở lại trang thấy TKB đã lưu
      mà không cần file. Trường cập nhật file → đọc file mới: hệ thống đối chiếu lớp đã lưu (còn / đổi lịch /
      không còn) và chọn sẵn các lớp còn để xếp lại. */
const THU = { 2: "Thứ 2", 3: "Thứ 3", 4: "Thứ 4", 5: "Thứ 5", 6: "Thứ 6", 7: "Thứ 7", 8: "Chủ nhật" };
const THU_NGAN = { 2: "T2", 3: "T3", 4: "T4", 5: "T5", 6: "T6", 7: "T7", 8: "CN" };
const MAU_MON = ["#fde2e3", "#e3effd", "#e4f5e9", "#fff3cc", "#efe6fb", "#fde9d9", "#dff4f4", "#f3f0e4", "#fbe3f1", "#e8eaf0"];
const VIEN_MON = ["#c9363d", "#3a6fb5", "#2f7d4f", "#a37a00", "#6c4ab0", "#b8611f", "#23807f", "#7a6a3a", "#a83b7c", "#5b6273"];
const KHOA_NGAY_NGHI = "ktpmud_ngay_nghi";
const KHOA_FILE_TKB = "ktpmud_tkb_file";       // {tai_khoan, luc, ten_tep, du_lieu}: danh sách lớp đọc từ file (~0,7 MB)
const KHOA_MON_TKB = "ktpmud_tkb_mon";         // {tai_khoan, mon: monChon}: tách riêng để đổi lớp không phải ghi lại cả file

let duLieuTkb = null;          // kết quả đọc file: {ky, mon: {ma_hp: {ten_hp, so_tc, lop: [...]}}, goi_y, ...}
let monChon = [];              // [{ma, lop, tn}]  — lớp chính / lớp thí nghiệm; "" = để hệ thống xếp
let tkbDaLuu = [];             // GET /api/tkb/da-luu
let kyDaLuuDangXem = null;
let ketQuaTkb = null;          // kết quả xếp
let paDangXem = 0;
let taiKhoanTkb = null;        // mã tài khoản đang đăng nhập: máy dùng chung thì không lấy nhầm file của người khác
const oTbTkb = () => document.getElementById("tb-tkb");

function khoiTaoTkb(maTaiKhoan) {
  taiKhoanTkb = maTaiKhoan;
  document.getElementById("nut-doc-file").addEventListener("click", docFileTkb);
  document.getElementById("tkb-nut-them").addEventListener("click", themMonTkb);
  document.getElementById("tkb-o-them").addEventListener("keydown", (e) => { if (e.key === "Enter") themMonTkb(); });
  document.getElementById("tkb-them-gio-ban").addEventListener("click", () => themDongGioBan({ thu: 2, gio_bat_dau: "18:00", gio_ket_thuc: "21:00", ghi_chu: "" }));
  document.getElementById("nut-xep-tkb").addEventListener("click", xepTkb);
  document.getElementById("nut-luu-tkb").addEventListener("click", luuPhuongAn);
  document.getElementById("nut-xoa-tkb").addEventListener("click", xoaTkbDaLuu);
  document.getElementById("nut-luu-dang-hoc").addEventListener("click", luuTkbDangHoc);
  veNgayNghi();
  taiGioBan();
  taiTkbDaLuu();
  napFileDaNho();
}

/* ---------- 1. Đọc file ---------- */
/* Nhớ / nạp lại danh sách lớp trên trình duyệt. Trình duyệt chặn lưu hoặc hết chỗ → bỏ qua (chỉ phải tải file lại). */
function nhoFile(tenTep) {
  // Chỉ nhớ phần của file; gợi ý môn và đối chiếu TKB đã lưu thay đổi theo thời gian nên không nhớ
  const { ky, so_lop, bo_qua, mon } = duLieuTkb;
  try {
    localStorage.setItem(KHOA_FILE_TKB, JSON.stringify(
      { tai_khoan: taiKhoanTkb, luc: Date.now(), ten_tep: tenTep, du_lieu: { ky, so_lop, bo_qua, mon } }));
    return true;
  } catch {
    try { localStorage.removeItem(KHOA_FILE_TKB); } catch { /* bỏ qua */ }     // không để lại file cũ gây nhầm
    return false;
  }
}

function nhoMonChon() {
  try { localStorage.setItem(KHOA_MON_TKB, JSON.stringify({ tai_khoan: taiKhoanTkb, mon: monChon })); } catch { /* bỏ qua */ }
}

function napFileDaNho() {
  try {
    const f = JSON.parse(localStorage.getItem(KHOA_FILE_TKB) || "null");
    if (!f || f.tai_khoan !== taiKhoanTkb) return;
    const m = JSON.parse(localStorage.getItem(KHOA_MON_TKB) || "null");
    duLieuTkb = f.du_lieu;
    const coLop = (ma, lop) => duLieuTkb.mon[ma].lop.some(l => l.ma_lop === lop);
    monChon = (m && m.tai_khoan === taiKhoanTkb ? m.mon : [])
      .filter(c => duLieuTkb.mon[c.ma])
      .map(c => ({ ma: c.ma, lop: coLop(c.ma, c.lop) ? c.lop : "", tn: coLop(c.ma, c.tn) ? c.tn : "" }));
    hienDuLieuFile(`Đang dùng file đã tải lúc ${new Date(f.luc).toLocaleString("vi-VN")}` + (f.ten_tep ? ` (${f.ten_tep})` : "")
      + ", nhớ trên trình duyệt này. Trường cập nhật file thì chọn file mới rồi bấm Đọc file. ");
  } catch {                    // dữ liệu nhớ bị hỏng: xóa, coi như chưa tải file
    duLieuTkb = null;
    monChon = [];
    document.getElementById("tkb-sau-file").hidden = true;
    document.getElementById("tkb-tom-tat-file").textContent = "";
    try { localStorage.removeItem(KHOA_FILE_TKB); localStorage.removeItem(KHOA_MON_TKB); } catch { /* bỏ qua */ }
  }
}

/* Hiện tóm tắt file + bước 2–4 từ duLieuTkb (vừa đọc hoặc nạp lại từ trình duyệt). */
function hienDuLieuFile(chuDau = "", chuCuoi = "") {
  const b = duLieuTkb.bo_qua;
  document.getElementById("tkb-tom-tat-file").textContent = chuDau +
    `${duLieuTkb.ky ? tenHocKy(duLieuTkb.ky) : "Không rõ kỳ"}: ${duLieuTkb.so_lop.toLocaleString("vi-VN")} lớp ` +
    `của ${Object.keys(duLieuTkb.mon).length} môn trong chương trình của bạn (đã bỏ ${b.huy} dòng lớp hủy, ` +
    `${b.khac_chuong_trinh} dòng chương trình khác).` + chuCuoi;
  const ds = document.getElementById("tkb-ds-co-lop");
  ds.replaceChildren();
  for (const [ma, m] of Object.entries(duLieuTkb.mon)) ds.appendChild(new Option(`${ma} — ${m.ten_hp}`, ma));
  ketQuaTkb = null;
  document.getElementById("tkb-ket-qua").hidden = true;
  document.getElementById("tkb-sau-file").hidden = false;
  veDanhSachMon();
}

async function docFileTkb() {
  const tep = document.getElementById("tkb-file").files[0];
  if (!tep) { hienThongBao(oTbTkb(), "Chọn file TKB trước (.xlsx hoặc .csv)"); return; }
  if (tep.size > 10 * 1024 * 1024) { hienThongBao(oTbTkb(), "File lớn hơn 10 MB"); return; }
  const nut = document.getElementById("nut-doc-file");
  const tomTat = document.getElementById("tkb-tom-tat-file");
  const tomTatCu = tomTat.textContent;
  nut.disabled = true;
  nut.textContent = "Đang đọc…";
  tomTat.textContent = "Đang đọc file, có thể mất vài giây với file lớn.";
  anThongBao(oTbTkb());
  try {
    const fd = new FormData();
    fd.append("file", tep);                              // tên trường "file" khớp tham số của API
    duLieuTkb = await goiApi("/api/tkb/doc-file", { method: "POST", tep: fd });
    monChon = duLieuTkb.goi_y.map(ma => ({ ma, lop: "", tn: "" }));
    veDoiChieu(duLieuTkb.da_luu);
    hienDuLieuFile("", nhoFile(tep.name) ? " Đã nhớ trên trình duyệt này, lần sau không cần tải lại."
      : " Trình duyệt không cho nhớ file, lần sau cần tải lại.");
    document.getElementById("tkb-khong-mo").textContent = duLieuTkb.goi_y_khong_mo.length
      ? `Trong kế hoạch nhưng file không có lớp (kỳ này không mở): ${duLieuTkb.goi_y_khong_mo.join(", ")}` : "";
  } catch (loi) {
    tomTat.textContent = tomTatCu;                       // đọc file mới lỗi: vẫn dùng tiếp file cũ (nếu có)
    hienThongBao(oTbTkb(), loi.message);
  } finally {
    nut.disabled = false;
    nut.textContent = "Đọc file";
  }
}

/* ---------- 2. Danh sách môn + chọn lớp ---------- */
function gio(phut) {
  return `${String(Math.floor(phut / 60)).padStart(2, "0")}:${String(phut % 60).padStart(2, "0")}`;
}
function lichNgan(lop) {
  if (!lop.buoi.length) return "chưa có lịch";
  return lop.buoi.map(b => `${THU_NGAN[b.thu]} ${gio(b.bat_dau)}–${gio(b.ket_thuc)}`).join(", ");
}
function lopDay(l) { return l.sl_max !== null && l.sl_dk !== null && l.sl_dk >= l.sl_max; }

function veDanhSachMon() {
  const khung = document.getElementById("tkb-ds-mon");
  khung.replaceChildren();
  nhoMonChon();                // mọi lần thêm / bỏ môn đều vẽ lại danh sách → nhớ luôn ở đây
  let tc = 0;
  for (const [i, chon] of monChon.entries()) {
    const mon = duLieuTkb.mon[chon.ma];
    tc += mon.so_tc || 0;
    const dong = document.createElement("div");
    dong.className = "tkb-mon";
    const ten = document.createElement("div");
    ten.className = "tkb-mon-ten";
    const ma = document.createElement("b");
    ma.textContent = chon.ma;
    ten.append(ma, ` ${mon.ten_hp}`);
    const phu = document.createElement("span");
    phu.className = "nhan-nho";
    phu.textContent = ` · ${mon.so_tc ?? "?"} TC · ${mon.lop.length} lớp`;
    ten.appendChild(phu);

    // Lớp chính (LT, BT, LT+BT…) và lớp thí nghiệm chọn riêng: môn cần TN phải đăng ký đủ cả hai
    const lopChinh = mon.lop.filter(l => l.loai !== "TN"), lopTn = mon.lop.filter(l => l.loai === "TN");
    const oChon = document.createElement("div");
    oChon.className = "tkb-chon-lop";
    oChon.appendChild(taoChonLop(lopChinh, chon, "lop", `Lớp của ${chon.ma}`, "Lớp: để hệ thống xếp"));
    if (lopTn.length) oChon.appendChild(taoChonLop(lopTn, chon, "tn", `Lớp thí nghiệm của ${chon.ma}`, "Thí nghiệm: để hệ thống xếp"));

    const xoa = document.createElement("button");
    xoa.className = "chip-xoa";
    xoa.textContent = "×";
    xoa.setAttribute("aria-label", `Bỏ ${chon.ma}`);
    xoa.addEventListener("click", () => { monChon.splice(i, 1); veDanhSachMon(); });
    dong.append(ten, oChon, xoa);
    khung.appendChild(dong);
  }
  if (!monChon.length) {
    const trong = document.createElement("p");
    trong.className = "phu";
    trong.textContent = "Chưa có môn nào. Gõ mã môn bên dưới để thêm (hoặc lưu một kế hoạch có môn ở kỳ này).";
    khung.appendChild(trong);
  }
  document.getElementById("tkb-dem-mon").textContent = monChon.length ? `${monChon.length} môn, ${tc} TC` : "";
}

function taoChonLop(dsLop, chon, khoa, nhanAria, chuMacDinh) {
  const o = document.createElement("select");
  o.className = "chon-mon";
  o.setAttribute("aria-label", nhanAria);
  o.add(new Option(chuMacDinh, ""));
  const theoLoai = {};
  for (const l of dsLop) (theoLoai[l.loai || "Khác"] ||= []).push(l);
  for (const [loai, ds] of Object.entries(theoLoai)) {
    const nhom = document.createElement("optgroup");
    nhom.label = loai;
    for (const l of ds.sort((a, b) => a.ma_lop.localeCompare(b.ma_lop))) {
      const kem = l.ma_lop_kem ? ` (kèm ${l.ma_lop_kem})` : "";
      const siSo = l.sl_max !== null ? ` · ${l.sl_dk ?? "?"}/${l.sl_max}${lopDay(l) ? " đầy" : ""}` : "";
      nhom.appendChild(new Option(`${l.ma_lop}${kem} · ${lichNgan(l)}${siSo}`, l.ma_lop));
    }
    o.appendChild(nhom);
  }
  o.value = chon[khoa];
  o.addEventListener("change", () => { chon[khoa] = o.value; nhoMonChon(); });
  return o;
}

function themMonTkb() {
  const o = document.getElementById("tkb-o-them");
  const ma = o.value.trim().split(/\s/)[0].toUpperCase();
  if (!ma) return;
  if (!duLieuTkb.mon[ma]) {
    hienThongBao(oTbTkb(), `${ma}: file không có lớp nào của môn này (kỳ này không mở, hoặc môn không thuộc chương trình của bạn)`);
    return;
  }
  if (monChon.some(m => m.ma === ma)) { hienThongBao(oTbTkb(), `${ma} đã có trong danh sách`); return; }
  if (monChon.length >= 15) { hienThongBao(oTbTkb(), "Tối đa 15 môn"); return; }
  monChon.push({ ma, lop: "", tn: "" });
  o.value = "";
  anThongBao(oTbTkb());
  veDanhSachMon();
}

/* ---------- 3. Giờ bận + ngày muốn nghỉ ---------- */
async function taiGioBan() {
  try {
    const ds = await goiApi("/api/tkb/gio-ban");
    for (const g of ds) themDongGioBan(g);
  } catch (loi) {
    hienThongBao(oTbTkb(), loi.message);
  }
}

function themDongGioBan(g) {
  const khung = document.getElementById("tkb-gio-ban");
  if (khung.children.length >= 30) { hienThongBao(oTbTkb(), "Tối đa 30 khoảng giờ bận"); return; }
  const dong = document.createElement("div");
  dong.className = "tkb-dong-ban";
  const thu = document.createElement("select");
  thu.className = "chon-ky gb-thu";
  for (const [so, ten] of Object.entries(THU)) thu.add(new Option(ten, so));
  thu.value = String(g.thu);
  const tu = Object.assign(document.createElement("input"), { type: "time", className: "o-gio gb-tu", value: g.gio_bat_dau });
  const den = Object.assign(document.createElement("input"), { type: "time", className: "o-gio gb-den", value: g.gio_ket_thuc });
  const ghiChu = Object.assign(document.createElement("input"), {
    type: "text", className: "o-tim gb-ghi-chu", value: g.ghi_chu || "", maxLength: 100, placeholder: "Ghi chú (đi làm thêm…)" });
  tu.setAttribute("aria-label", "Từ giờ");
  den.setAttribute("aria-label", "Đến giờ");
  const xoa = document.createElement("button");
  xoa.className = "chip-xoa";
  xoa.textContent = "×";
  xoa.setAttribute("aria-label", "Xóa giờ bận này");
  xoa.addEventListener("click", () => dong.remove());
  const den_ = document.createElement("span");
  den_.textContent = "–";
  dong.append(thu, tu, den_, den, ghiChu, xoa);
  khung.appendChild(dong);
}

function docGioBan() {
  const ds = [];
  for (const dong of document.querySelectorAll("#tkb-gio-ban .tkb-dong-ban")) {
    const tu = dong.querySelector(".gb-tu").value, den = dong.querySelector(".gb-den").value;
    const sai = !tu || !den || tu >= den;
    dong.classList.toggle("sai", sai);
    if (sai) throw new Error("Giờ bận: giờ bắt đầu phải trước giờ kết thúc");
    ds.push({ thu: Number(dong.querySelector(".gb-thu").value), gio_bat_dau: tu, gio_ket_thuc: den,
              ghi_chu: dong.querySelector(".gb-ghi-chu").value.trim() || null });
  }
  return ds;
}

function veNgayNghi() {
  let daLuu = [];
  try { daLuu = JSON.parse(localStorage.getItem(KHOA_NGAY_NGHI) || "[]"); } catch { /* bỏ qua */ }
  const khung = document.getElementById("tkb-ngay-nghi");
  for (const [so, ten] of Object.entries(THU)) {
    const nhan = document.createElement("label");
    nhan.className = "chon-o";
    const o = Object.assign(document.createElement("input"), { type: "checkbox", value: so, checked: daLuu.includes(Number(so)) });
    o.addEventListener("change", () => {
      try { localStorage.setItem(KHOA_NGAY_NGHI, JSON.stringify(ngayNghi())); } catch { /* bỏ qua */ }
    });
    nhan.append(o, ten);
    khung.appendChild(nhan);
  }
}
function ngayNghi() {
  return [...document.querySelectorAll("#tkb-ngay-nghi input:checked")].map(o => Number(o.value));
}

/* ---------- 4. Xếp ---------- */
async function xepTkb() {
  anThongBao(oTbTkb());
  if (!monChon.length) { hienThongBao(oTbTkb(), "Chưa chọn môn nào"); return; }
  let gioBan;
  try { gioBan = docGioBan(); } catch (loi) { hienThongBao(oTbTkb(), loi.message); return; }
  const nut = document.getElementById("nut-xep-tkb");
  const trangThai = document.getElementById("tkb-trang-thai");
  nut.disabled = true;
  trangThai.textContent = "Đang xếp…";
  try {
    await goiApi("/api/tkb/gio-ban", { method: "PUT", json: { gio_ban: gioBan } });   // lưu giờ bận trước
    const than = {
      // Chỉ gửi lớp của các môn đã chọn (vài chục KB), không gửi lại cả file
      mon_tkb: Object.fromEntries(monChon.map(m => [m.ma, duLieuTkb.mon[m.ma]])),
      danh_sach_mon: monChon.map(m => m.ma),
      co_dinh: Object.fromEntries(monChon.filter(m => m.lop || m.tn).map(m => [m.ma, [m.lop, m.tn].filter(Boolean)])),
      ngay_nghi: ngayNghi(),
    };
    ketQuaTkb = await goiApi("/api/tkb/xep", { method: "POST", json: than });
    trangThai.textContent = `Đã xếp ${ketQuaTkb.phuong_an.length} phương án. Giờ bận đã được lưu.`;
    paDangXem = 0;
    veKetQuaTkb();
  } catch (loi) {
    trangThai.textContent = "";
    hienThongBao(oTbTkb(), loi.message);
  } finally {
    nut.disabled = false;
  }
}

function veKetQuaTkb() {
  const kq = ketQuaTkb;
  document.getElementById("tkb-ket-qua").hidden = false;
  const nutPa = document.getElementById("tkb-cac-pa");
  nutPa.replaceChildren();
  for (const [i, pa] of kq.phuong_an.entries()) {
    const nut = document.createElement("button");
    nut.className = "tab" + (i === paDangXem ? " dang-chon" : "");
    nut.setAttribute("role", "tab");
    nut.setAttribute("aria-selected", i === paDangXem);
    nut.textContent = `Phương án ${i + 1} · ${pa.diem.so_ngay} ngày`;
    nut.addEventListener("click", () => { paDangXem = i; veKetQuaTkb(); });
    nutPa.appendChild(nut);
  }

  const nhac = document.getElementById("tkb-nhac");
  nhac.replaceChildren();
  const them = (chu, loai) => { const li = document.createElement("li"); li.className = loai; li.textContent = chu; nhac.appendChild(li); };
  if (kq.khong_mo.length) them(`Không có lớp trong file: ${kq.khong_mo.join(", ")}`, "nhac-do");
  for (const x of kq.khong_xep_duoc) them(`${x.ma_hp} (${x.phan}): ${x.ly_do}`, "nhac-do");
  const pa = kq.phuong_an[paDangXem];
  if (!pa) {
    them("Không xếp được phương án nào. Thử bỏ bớt giờ bận, bỏ lớp tự chọn, hoặc bớt môn.", "nhac-do");
    document.getElementById("tkb-luoi").replaceChildren();
    document.querySelector("#tkb-bang-lop tbody").replaceChildren();
    return;
  }
  if (pa.bo_qua.length) them(`Không xếp được đủ môn (trùng lịch): phương án này bỏ ${pa.bo_qua.join(", ")}`, "nhac-do");
  if (pa.diem.ngay_nghi_phai_hoc) them(`Phải học ${pa.diem.ngay_nghi_phai_hoc} ngày trong ngày muốn nghỉ (không né được)`, "nhac-vang");
  if (pa.diem.lop_day) them(`${pa.diem.lop_day} lớp đã đủ sĩ số lúc trường xuất file: có thể không đăng ký được`, "nhac-vang");
  them(`${pa.diem.so_ngay} ngày lên trường · ${pa.diem.buoi_toi} buổi tối · trống giữa các buổi ${Math.round(pa.diem.phut_trong / 60 * 10) / 10} giờ/tuần`, "nhac-xam");
  if (!kq.da_xet_het) them("Nhiều lựa chọn quá, hệ thống dừng sớm: có thể còn phương án tốt hơn.", "nhac-xam");

  veLuoiTuan(document.getElementById("tkb-luoi"), pa.lop, kq.gio_ban, kq.ngay_nghi);
  veBangLop(document.querySelector("#tkb-bang-lop tbody"), pa.lop);
  const nutLuu = document.getElementById("nut-luu-tkb");
  nutLuu.hidden = !duLieuTkb.ky;
  nutLuu.textContent = `Lưu phương án ${paDangXem + 1}`;
}

/* Bảng tuần: mỗi thứ một cột, buổi học là ô đặt theo giờ (top = giờ bắt đầu, cao = thời lượng). */
function veLuoiTuan(luoi, cacLop, gioBan, ngayNghiDs) {
  luoi.replaceChildren();
  const cacMon = [...new Set(cacLop.map(l => l.ma_hp))];
  const buoi = cacLop.flatMap(l => l.buoi.map(b => ({ ...b, lop: l, mau: cacMon.indexOf(l.ma_hp) % MAU_MON.length })));
  const ban = gioBan.map(g => ({ thu: g.thu, bat_dau: phutCua(g.gio_bat_dau), ket_thuc: phutCua(g.gio_ket_thuc), ghi_chu: g.ghi_chu }));
  const cacThu = [2, 3, 4, 5, 6].concat([7, 8].filter(t => buoi.some(b => b.thu === t) || ban.some(g => g.thu === t)));
  const tat = buoi.concat(ban);
  const dau = Math.floor(Math.min(390, ...tat.map(b => b.bat_dau)) / 60) * 60;      // ít nhất từ 6:30
  const cuoi = Math.ceil(Math.max(1050, ...tat.map(b => b.ket_thuc)) / 60) * 60;    // ít nhất đến 17:30
  const TL = 0.8;                                                                    // px mỗi phút
  luoi.style.setProperty("--so-cot", cacThu.length);
  luoi.style.setProperty("--cao", `${(cuoi - dau) * TL}px`);

  const cotGio = document.createElement("div");
  cotGio.className = "cot-gio";
  cotGio.appendChild(document.createElement("div")).className = "dau-cot";
  const thanGio = cotGio.appendChild(document.createElement("div"));
  thanGio.className = "than-cot";
  for (let p = dau; p <= cuoi; p += 60) {
    const nhan = thanGio.appendChild(document.createElement("span"));
    nhan.className = "moc-gio";
    nhan.style.top = `${(p - dau) * TL}px`;
    nhan.textContent = gio(p);
  }
  luoi.appendChild(cotGio);

  for (const t of cacThu) {
    const cot = document.createElement("div");
    cot.className = "cot-thu" + (ngayNghiDs.includes(t) ? " ngay-nghi" : "");
    const tieuDe = cot.appendChild(document.createElement("div"));
    tieuDe.className = "dau-cot";
    tieuDe.textContent = THU[t] + (ngayNghiDs.includes(t) ? " (muốn nghỉ)" : "");
    const than = cot.appendChild(document.createElement("div"));
    than.className = "than-cot";
    for (let p = dau + 60; p < cuoi; p += 60) {
      const k = than.appendChild(document.createElement("div"));
      k.className = "ke-gio";
      k.style.top = `${(p - dau) * TL}px`;
    }
    for (const g of ban.filter(g => g.thu === t)) {
      const o = than.appendChild(document.createElement("div"));
      o.className = "o-ban";
      o.style.top = `${(g.bat_dau - dau) * TL}px`;
      o.style.height = `${(g.ket_thuc - g.bat_dau) * TL}px`;
      o.textContent = `Bận${g.ghi_chu ? ": " + g.ghi_chu : ""}`;
    }
    // Hai buổi trùng giờ nhưng khác tuần (ví dụ thí nghiệm vài tuần) → chia làn, đặt cạnh nhau
    const trongNgay = buoi.filter(b => b.thu === t).sort((a, b) => a.bat_dau - b.bat_dau);
    const lan = [];
    for (const b of trongNgay) {
      let k = lan.findIndex(ketThuc => ketThuc <= b.bat_dau);
      if (k === -1) { k = lan.length; lan.push(0); }
      lan[k] = b.ket_thuc;
      b.lan = k;
    }
    for (const b of trongNgay) {
      const o = than.appendChild(document.createElement("div"));
      o.className = "o-hoc";
      o.style.top = `${(b.bat_dau - dau) * TL}px`;
      o.style.height = `${(b.ket_thuc - b.bat_dau) * TL}px`;
      o.style.left = `${(b.lan / lan.length) * 100}%`;
      o.style.width = `calc(${100 / lan.length}% - 4px)`;
      o.style.background = MAU_MON[b.mau];
      o.style.borderLeftColor = VIEN_MON[b.mau];
      o.title = `${b.lop.ma_hp} ${b.lop.ten_hp} · lớp ${b.lop.ma_lop} (${b.lop.loai}) · ${gio(b.bat_dau)}–${gio(b.ket_thuc)} · ${b.phong || ""} · tuần ${b.tuan || "cả kỳ"}`;
      const ma = o.appendChild(document.createElement("b"));
      ma.textContent = `${b.lop.ma_hp} ${b.lop.loai}`;
      o.append(` ${gio(b.bat_dau)}–${gio(b.ket_thuc)}`);
      if (b.phong) o.append(` · ${b.phong}`);
    }
    luoi.appendChild(cot);
  }
}
function phutCua(hhmm) { const [h, m] = hhmm.split(":").map(Number); return h * 60 + m; }

function veBangLop(than, cacLop) {
  than.replaceChildren();
  for (const l of cacLop) {
    const goc = (duLieuTkb?.mon[l.ma_hp]?.lop || []).find(x => x.ma_lop === l.ma_lop);
    const tr = than.insertRow();
    const tdMon = tr.insertCell();
    const ma = tdMon.appendChild(document.createElement("b"));
    ma.textContent = l.ma_hp;
    tdMon.append(` ${l.ten_hp}`);
    const tdLop = tr.insertCell();
    tdLop.textContent = l.ma_lop;
    if (l.co_dinh) tdLop.append(" ", Object.assign(document.createElement("span"), { className: "nhan-ok", textContent: "tự chọn" }));
    if (l.lop_cung_gio?.length) {
      const phu = tdLop.appendChild(document.createElement("div"));
      phu.className = "nhan-nho";
      phu.textContent = `Lớp cùng giờ: ${l.lop_cung_gio.join(", ")}`;
    }
    tr.insertCell().textContent = l.loai;
    tr.insertCell().textContent = l.buoi.length
      ? l.buoi.map(b => `${THU_NGAN[b.thu]} ${gio(b.bat_dau)}–${gio(b.ket_thuc)}${b.phong ? " " + b.phong : ""}`).join("; ")
      : "Chưa có lịch";
    tr.insertCell().textContent = [...new Set(l.buoi.map(b => b.tuan || "cả kỳ"))].join("; ") || "—";
    const tdSiSo = tr.insertCell();
    tdSiSo.textContent = goc && goc.sl_max !== null ? `${goc.sl_dk ?? "?"}/${goc.sl_max}` : "—";
    if (l.day) tdSiSo.append(" ", Object.assign(document.createElement("span"), { className: "nhan-do", textContent: "đầy" }));
  }
}

/* ---------- 5. TKB đã lưu ---------- */
async function luuPhuongAn() {
  const pa = ketQuaTkb?.phuong_an[paDangXem];
  if (!pa || !duLieuTkb?.ky) return;
  const daCo = tkbDaLuu.some(t => t.ma_hoc_ky === duLieuTkb.ky);
  if (daCo && !confirm(`Đã lưu thời khóa biểu ${tenHocKy(duLieuTkb.ky)}. Thay bằng phương án ${paDangXem + 1}?`)) return;
  try {
    await goiApi(`/api/tkb/da-luu/${duLieuTkb.ky}`, { method: "PUT", json: {
      lop: pa.lop.map(l => ({ ma_hp: l.ma_hp, ma_lop: l.ma_lop, loai: l.loai, buoi: l.buoi })) } });
    hienThongBao(oTbTkb(), `Đã lưu thời khóa biểu ${tenHocKy(duLieuTkb.ky)} (phương án ${paDangXem + 1}).`, "ok");
    kyDaLuuDangXem = duLieuTkb.ky;
    await taiTkbDaLuu();
  } catch (loi) {
    hienThongBao(oTbTkb(), loi.message);
  }
}

async function taiTkbDaLuu() {
  try {
    tkbDaLuu = await goiApi("/api/tkb/da-luu");
  } catch (loi) {
    hienThongBao(oTbTkb(), loi.message);
    return;
  }
  const the = document.getElementById("tkb-da-luu");
  the.hidden = !tkbDaLuu.length;
  if (!tkbDaLuu.length) return;
  if (!tkbDaLuu.some(t => t.ma_hoc_ky === kyDaLuuDangXem)) kyDaLuuDangXem = tkbDaLuu[0].ma_hoc_ky;
  const chon = document.getElementById("tkb-ky-da-luu");
  chon.replaceChildren(...tkbDaLuu.map(t => new Option(tenHocKy(t.ma_hoc_ky), t.ma_hoc_ky)));
  chon.value = kyDaLuuDangXem;
  chon.onchange = () => { kyDaLuuDangXem = chon.value; veTkbDaLuu(); };
  veTkbDaLuu();
}

function veTkbDaLuu() {
  const t = tkbDaLuu.find(x => x.ma_hoc_ky === kyDaLuuDangXem);
  const soMon = new Set(t.lop.map(l => l.ma_hp)).size;
  document.getElementById("tkb-mo-ta-da-luu").textContent =
    `${soMon} môn, ${t.lop.length} lớp · lưu lúc ${new Date(t.ngay_luu).toLocaleString("vi-VN")}. ` +
    "Trường cập nhật file TKB thì đọc file mới ở dưới: hệ thống báo lớp nào đổi lịch / không còn và chọn sẵn các lớp còn để xếp lại.";
  veLuoiTuan(document.getElementById("tkb-luoi-da-luu"), t.lop, [], []);
  veBangLop(document.querySelector("#tkb-bang-da-luu tbody"), t.lop);
}

async function xoaTkbDaLuu() {
  if (!confirm(`Xóa thời khóa biểu đã lưu ${tenHocKy(kyDaLuuDangXem)}?`)) return;
  try {
    await goiApi(`/api/tkb/da-luu/${kyDaLuuDangXem}`, { method: "DELETE" });
    await taiTkbDaLuu();
  } catch (loi) {
    hienThongBao(oTbTkb(), loi.message);
  }
}

/* Đọc file mới mà kỳ này đã lưu TKB: báo lớp nào còn / đổi lịch / không còn, chọn sẵn lớp còn trong file */
function veDoiChieu(daLuu) {
  const ds = document.getElementById("tkb-doi-chieu");
  ds.replaceChildren();
  if (!daLuu) return;
  const them = (chu, loai) => { const li = document.createElement("li"); li.className = loai; li.textContent = chu; ds.appendChild(li); };
  const nhom = { con: [], doi_lich: [], khong_con: [] };
  for (const x of daLuu.doi_chieu) nhom[x.trang_thai].push(`${x.ma_hp} lớp ${x.ma_lop} (${x.loai})`);
  them(`Kỳ này đã lưu TKB (${new Date(daLuu.ngay_luu).toLocaleString("vi-VN")}). Các lớp còn trong file mới được chọn sẵn để xếp lại.`, "nhac-xam");
  if (nhom.doi_lich.length) them(`Đổi lịch so với lúc lưu: ${nhom.doi_lich.join(", ")}`, "nhac-vang");
  if (nhom.khong_con.length) them(`Không còn trong file mới (bị hủy hoặc đổi mã): ${nhom.khong_con.join(", ")} — hệ thống sẽ chọn lớp khác`, "nhac-do");
  if (!nhom.doi_lich.length && !nhom.khong_con.length) them("Mọi lớp đã lưu vẫn giữ nguyên lịch.", "nhac-xam");
  // Chọn sẵn: lớp chính ưu tiên lớp con (BT/TH có kèm LT) vì nó xác định đúng cặp LT + BT
  for (const chon of monChon) {
    const giu = daLuu.lop_giu[chon.ma] || [];
    const lopMon = duLieuTkb.mon[chon.ma].lop.filter(l => giu.includes(l.ma_lop));
    const chinh = lopMon.filter(l => l.loai !== "TN");
    chon.lop = (chinh.find(l => l.ma_lop_kem) || chinh[0])?.ma_lop || "";
    chon.tn = lopMon.find(l => l.loai === "TN")?.ma_lop || "";
  }
  veDanhSachMon();
}


/* ---------- Bước B: TKB kỳ đang học (tự chọn lớp, không xếp) ----------
   Mỗi môn phải chọn lớp chính; lớp con (BT/TH) "kèm" lớp LT thì tự thêm lớp LT đó; lớp thí nghiệm thêm nếu chọn.
   Lưu → PUT /api/tkb/dang-hoc/{kỳ của file}: lưu đè TKB kỳ đó + các môn thành "môn đang học". */
function lopDaChon() {
  const loi = [], lop = [];
  for (const chon of monChon) {
    const mon = duLieuTkb.mon[chon.ma];
    if (!chon.lop) { loi.push(chon.ma); continue; }
    const tim = (ma) => mon.lop.find(l => l.ma_lop === ma);
    const chinh = tim(chon.lop);
    const cac = [chinh];
    if (chinh.ma_lop_kem && tim(chinh.ma_lop_kem)) cac.push(tim(chinh.ma_lop_kem));
    if (chon.tn) cac.push(tim(chon.tn));
    for (const l of cac) {
      if (!lop.some(x => x.ma_lop === l.ma_lop)) {
        lop.push({ ma_hp: chon.ma, ma_lop: l.ma_lop, loai: l.loai, buoi: l.buoi.map(b => ({ thu: b.thu,
          bat_dau: b.bat_dau, ket_thuc: b.ket_thuc, tuan: b.tuan || "", phong: b.phong || "" })) });
      }
    }
  }
  return { loi, lop };
}

async function luuTkbDangHoc() {
  if (!duLieuTkb?.ky) { hienThongBao(oTbTkb(), "File không ghi rõ kỳ học, không lưu được thời khóa biểu đang học"); return; }
  if (!monChon.length) { hienThongBao(oTbTkb(), "Chưa có môn nào"); return; }
  const { loi, lop } = lopDaChon();
  if (loi.length) { hienThongBao(oTbTkb(), `Chọn lớp đang học cho: ${loi.join(", ")} (hoặc bỏ môn đó khỏi danh sách)`); return; }
  const ky = duLieuTkb.ky;
  const daCo = tkbDaLuu.some(t => t.ma_hoc_ky === ky);
  if (daCo && !confirm(`Đã lưu thời khóa biểu ${tenHocKy(ky)}. Thay bằng các lớp đang học vừa chọn?`)) return;
  try {
    const kq = await goiApi(`/api/tkb/dang-hoc/${ky}`, { method: "PUT", json: { lop } });
    hienThongBao(oTbTkb(), `Đã lưu thời khóa biểu đang học ${tenHocKy(ky)}: ${kq.dang_hoc.length} môn là môn đang học`
      + (kq.bo_dang_hoc.length ? `; bỏ đang học: ${kq.bo_dang_hoc.join(", ")}` : "") + ". Xem ở Tổng quan và Kết quả học tập.", "ok");
    kyDaLuuDangXem = ky;
    await taiTkbDaLuu();
    // Kỳ của file thành kỳ hiện tại (nhớ trên trình duyệt; khung "Môn đang học" ở trang Kết quả học tập đọc lại)
    try { localStorage.setItem(KHOA_KY_HT, ky); } catch { /* bỏ qua */ }
    sauKhiDoiDangHoc();                                      // dang-hoc.js
  } catch (e) {
    hienThongBao(oTbTkb(), e.message);
  }
}
