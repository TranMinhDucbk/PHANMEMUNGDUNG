/* dang-hoc.js — "Kỳ hiện tại + Môn đang học", dùng chung (bố cục lại 19/12: khung nằm ở trang Kết quả học tập;
   trang Kế hoạch / Thời khóa biểu chỉ đọc kỳ hiện tại qua kyHienTai()).
   Trang nào có khung thì gọi khoiTaoKyHienTai(); muốn làm gì sau khi đổi kỳ / môn đang học thì định nghĩa
   hàm sauKhiDoiDangHoc() (không định nghĩa thì bỏ qua). */
const oTbDangHoc = () => document.getElementById("tb-dang-hoc");
function sauKhiDoiDangHoc() {
  if (typeof window.khiDoiDangHoc === "function") window.khiDoiDangHoc();
}

/* ---------- Kỳ hiện tại + môn đang học ----------
   Kỳ hiện tại: sinh viên chọn (mặc định đoán theo ngày), nhớ trên trình duyệt này.
   Môn đang học = lần học CHƯA CÓ ĐIỂM ở kỳ hiện tại trong bảng điểm (dùng lại API nhập điểm:
   PUT /api/ket-qua với diem = null để thêm, DELETE /api/ket-qua/{ma_hp}/{ky} để bỏ). */
const KHOA_KY_HT = "ktpmud_ky_hien_tai";
let formDiem = null;                  // dữ liệu GET /api/ket-qua/form

function kyTheoNgay(d = new Date()) {
  const thang = d.getMonth() + 1;
  const nam = thang >= 9 ? d.getFullYear() : d.getFullYear() - 1;
  const ky = (thang >= 9 || thang === 1) ? 1 : (thang <= 6 ? 2 : 3);
  return `${nam}${ky}`;
}
function kyHienTai() {
  // Trang Kết quả học tập có ô chọn; trang khác đọc kỳ đã chọn (nhớ trên trình duyệt), không có thì theo ngày
  const o = document.getElementById("ky-hien-tai");
  if (o && o.value) return o.value;
  try { return localStorage.getItem(KHOA_KY_HT) || kyTheoNgay(); } catch { return kyTheoNgay(); }
}

async function khoiTaoKyHienTai() {
  const chon = document.getElementById("ky-hien-tai");
  const theoNgay = kyTheoNgay();
  // 3 kỳ trước … 2 kỳ sau kỳ theo ngày (kể cả kỳ hè)
  const ds = [theoNgay];
  for (let i = 0; i < 3; i++) ds.unshift(kyTruoc(ds[0]));
  for (let i = 0; i < 2; i++) ds.push(kySau(ds.at(-1)));
  for (const ky of ds) chon.add(new Option(tenHocKy(ky) + (ky === theoNgay ? " (theo ngày hôm nay)" : ""), ky));
  let daLuu = null;
  try { daLuu = localStorage.getItem(KHOA_KY_HT); } catch { /* bỏ qua */ }
  chon.value = ds.includes(daLuu) ? daLuu : theoNgay;
  chon.addEventListener("change", async () => {
    try { localStorage.setItem(KHOA_KY_HT, chon.value); } catch { /* bỏ qua */ }
    veMonDangHoc();
    sauKhiDoiDangHoc();
  });
  document.getElementById("nut-them-dang-hoc").addEventListener("click", themDangHoc);
  document.getElementById("o-them-dang-hoc").addEventListener("keydown", (e) => { if (e.key === "Enter") themDangHoc(); });
  await taiFormDiem();
}
function kySau(ky) { return ky.endsWith("3") ? `${Number(ky.slice(0, 4)) + 1}1` : ky.slice(0, 4) + (Number(ky[4]) + 1); }
function kyTruoc(ky) { return ky.endsWith("1") ? `${Number(ky.slice(0, 4)) - 1}3` : ky.slice(0, 4) + (Number(ky[4]) - 1); }

async function taiFormDiem() {
  formDiem = await goiApi("/api/ket-qua/form");
  const ds = document.getElementById("ds-mon-ctdt");
  ds.replaceChildren();
  for (const k of formDiem.cac_ky) {
    for (const m of k.mon) ds.appendChild(new Option(`${m.ma_hp} — ${m.ten_hp}`, m.ma_hp));
  }
  veMonDangHoc();
}

function tatCaMon() {
  return formDiem ? formDiem.cac_ky.flatMap(k => k.mon) : [];
}

function veMonDangHoc() {
  const ky = kyHienTai();
  document.getElementById("goi-y-ky-ht").textContent = ky === kyTheoNgay() ? "" : `Theo ngày hôm nay là ${tenHocKy(kyTheoNgay())}`;
  const khung = document.getElementById("cac-mon-dang-hoc");
  khung.replaceChildren();
  const dangHoc = tatCaMon().filter(m => m.cac_lan_hoc.some(l => l.ma_hoc_ky === ky && l.diem === null));
  let tc = 0;
  for (const m of dangHoc) {
    tc += m.so_tc;
    const chip = document.createElement("span");
    chip.className = "chip";
    const ma = document.createElement("b");
    ma.textContent = m.ma_hp;
    chip.append(ma, ` ${m.ten_hp} · ${m.so_tc} TC `);
    const xoa = document.createElement("button");
    xoa.className = "chip-xoa";
    xoa.textContent = "×";
    xoa.setAttribute("aria-label", `Bỏ ${m.ma_hp} khỏi môn đang học`);
    xoa.addEventListener("click", () => boDangHoc(m.ma_hp));
    chip.appendChild(xoa);
    khung.appendChild(chip);
  }
  if (!dangHoc.length) {
    const trong = document.createElement("span");
    trong.className = "phu";
    trong.textContent = `Chưa có môn nào đang học ở ${tenHocKy(ky)}.`;
    khung.appendChild(trong);
  }
  document.getElementById("dem-dang-hoc").textContent = dangHoc.length ? `${dangHoc.length} môn, ${tc} TC` : "";
}

async function themDangHoc() {
  const o = document.getElementById("o-them-dang-hoc");
  const ma = o.value.trim().split(/\s/)[0].toUpperCase();
  const ky = kyHienTai();
  const mon = tatCaMon().find(m => m.ma_hp === ma);
  if (!mon) {
    hienThongBao(oTbDangHoc(), `Không có môn ${ma || "(trống)"} trong chương trình đào tạo của bạn`);
    return;
  }
  if (mon.cac_lan_hoc.some(l => l.ma_hoc_ky === ky)) {
    hienThongBao(oTbDangHoc(), `${ma} đã có trong ${tenHocKy(ky)} (xem bảng điểm bên dưới)`);
    return;
  }
  try {
    await goiApi("/api/ket-qua", { method: "PUT", json: { diem: [{ ma_hp: ma, ma_hoc_ky: ky, diem: null }] } });
    o.value = "";
    anThongBao(oTbDangHoc());
    await taiFormDiem();
    sauKhiDoiDangHoc();
  } catch (loi) {
    hienThongBao(oTbDangHoc(), loi.message);
  }
}

async function boDangHoc(ma) {
  try {
    await goiApi(`/api/ket-qua/${encodeURIComponent(ma)}/${kyHienTai()}`, { method: "DELETE" });
    await taiFormDiem();
    sauKhiDoiDangHoc();
  } catch (loi) {
    hienThongBao(oTbDangHoc(), loi.message);
  }
}

