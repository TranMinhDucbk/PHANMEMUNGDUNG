/* Trang Kế hoạch học tập: khung trang + 4 tab.
   - Tab "Lộ trình học tập" (Planner): code ở lo-trinh.js
   - Tab "Thời khóa biểu": code ở tkb.js
   - Tab "Dự báo" (chặng 6, ML): code ở du-bao.js
   - Tab "Mục tiêu CPA" (What-if): code ở file này. Sinh viên chỉ chọn CPA mục tiêu (+ mức tối đa
     nghĩ mình đạt); GET /api/what-if trả kế hoạch kỳ tới, cách 1, cách 2. Không lưu gì. */
const oThongBao = document.getElementById("thong-bao");
const oThongBaoChung = document.getElementById("tb-chung");
const oCpa = document.getElementById("cpa-muc-tieu");
const oToiDa = document.getElementById("toi-da");
const oTc = document.getElementById("tc-toi-da");
const TEN_LOAI = { moi: "Môn mới", hoc_lai_f: "Học lại (đang F)", cai_thien: "Học cải thiện" };
let hen;          // debounce
let lanGoi = 0;   // chỉ vẽ kết quả của lần gọi mới nhất

(async () => {
  let toi;
  try {
    toi = await veKhung("ke-hoach", "user");
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
    return;
  }
  ganTab();
  ganCanhCao();
  await khoiTaoKyHienTai();
  khoiTaoLoTrinh();                 // lo-trinh.js
  khoiTaoWhatIf(toi);
  khoiTaoTkb();                     // tkb.js
  khoiTaoDuBao();                   // du-bao.js
})();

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
  return document.getElementById("ky-hien-tai").value || kyTheoNgay();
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
    taiLaiTatCa();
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
    hienThongBao(oThongBaoChung, `Không có môn ${ma || "(trống)"} trong chương trình đào tạo của bạn`);
    return;
  }
  if (mon.cac_lan_hoc.some(l => l.ma_hoc_ky === ky)) {
    hienThongBao(oThongBaoChung, `${ma} đã có trong ${tenHocKy(ky)} (xem trang Kết quả học tập)`);
    return;
  }
  try {
    await goiApi("/api/ket-qua", { method: "PUT", json: { diem: [{ ma_hp: ma, ma_hoc_ky: ky, diem: null }] } });
    o.value = "";
    anThongBao(oThongBaoChung);
    await taiFormDiem();
    taiLaiTatCa();
  } catch (loi) {
    hienThongBao(oThongBaoChung, loi.message);
  }
}

async function boDangHoc(ma) {
  try {
    await goiApi(`/api/ket-qua/${encodeURIComponent(ma)}/${kyHienTai()}`, { method: "DELETE" });
    await taiFormDiem();
    taiLaiTatCa();
  } catch (loi) {
    hienThongBao(oThongBaoChung, loi.message);
  }
}

/* Kỳ hiện tại / môn đang học đổi → tính lại lộ trình và tab What-if */
function taiLaiTatCa() {
  taiLaiLoTrinh();                    // lo-trinh.js
  if (oCpa.value) phanTich();
}

/* Ô "đang bị cảnh cáo học vụ": dùng chung cho cả 2 tab. Nhớ trên trình duyệt này (localStorage)
   cho tiện; không lưu lên máy chủ. Đổi thì tính lại cả lộ trình và kế hoạch kỳ tới. */
const KHOA_CANH_CAO = "ktpmud_canh_cao";
function dangCanhCao() {
  return document.getElementById("canh-cao").checked;
}
function mucKyToi() {
  return dangCanhCao() ? [8, 14] : [12, 24];          // quy chế: tín chỉ kỳ tới
}
function ganCanhCao() {
  const o = document.getElementById("canh-cao");
  try { o.checked = localStorage.getItem(KHOA_CANH_CAO) === "1"; } catch { /* trình duyệt chặn lưu: bỏ qua */ }
  capNhatMucKyToi();
  o.addEventListener("change", () => {
    try { localStorage.setItem(KHOA_CANH_CAO, o.checked ? "1" : "0"); } catch { /* bỏ qua */ }
    capNhatMucKyToi();
    tcTheoKy = {};                                     // lo-trinh.js: bỏ chỉnh riêng từng kỳ (mức quy chế đã đổi)
    if (luaChonLt) xemLoTrinh();
    if (oCpa.value) phanTich();
  });
}
function capNhatMucKyToi() {
  const [thap, cao] = mucKyToi();
  document.getElementById("muc-ky-toi").textContent = `${thap}–${cao}`;
  oTc.min = thap;
  oTc.max = cao;
  const v = Number(oTc.value);
  if (v > cao) oTc.value = cao;                       // đang 24 mà bật cảnh cáo → tự về 14
  if (v < thap) oTc.value = thap;
}

/* Tab: nhớ tab đang mở trên địa chỉ (#lo-trinh / #what-if) để tải lại trang vẫn đúng tab. */
function ganTab() {
  const moTab = (ten) => {
    for (const nut of document.querySelectorAll(".tab[data-tab]")) {
      const chon = nut.dataset.tab === ten;
      nut.classList.toggle("dang-chon", chon);
      nut.setAttribute("aria-selected", chon);
      document.getElementById(`tab-${nut.dataset.tab}`).hidden = !chon;
    }
  };
  for (const nut of document.querySelectorAll(".tab[data-tab]")) {
    nut.addEventListener("click", () => { history.replaceState(null, "", `#${nut.dataset.tab}`); moTab(nut.dataset.tab); });
  }
  const theoDiaChi = () => {
    const ten = location.hash.slice(1);
    moTab(document.getElementById(`tab-${ten}`) ? ten : "lo-trinh");
  };
  window.addEventListener("hashchange", theoDiaChi);      // bấm liên kết #what-if / #lo-trinh
  theoDiaChi();
}

async function khoiTaoWhatIf(toi) {
  try {
    const [mucTieu, cpa] = await Promise.all([
      goiApi("/api/what-if/muc-tieu"),
      goiApi(`/api/cpa/${encodeURIComponent(toi.mssv)}`),
    ]);
    if (cpa.cpa === null) {
      document.getElementById("khu-trong").hidden = false;
      return;
    }
    document.getElementById("khu-chinh").hidden = false;
    veMucTieu(mucTieu);
    veNutXepLoai(mucTieu.cac_muc);

    // Mặc định: xếp loại ngay trên CPA hiện tại (đang Khá 3.10 → gợi ý Giỏi 3.2)
    const tren = mucTieu.cac_muc.filter(m => m.cpa_can_dat !== null && m.cpa_can_dat > cpa.cpa).at(-1);
    oCpa.value = (tren ? tren.cpa_can_dat : 4).toFixed(2);

    oCpa.addEventListener("input", () => { clearTimeout(hen); hen = setTimeout(phanTich, 400); });
    oToiDa.addEventListener("change", phanTich);
    oTc.addEventListener("input", () => { clearTimeout(hen); hen = setTimeout(phanTich, 400); });
    await phanTich();
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
}

function veNutXepLoai(cacMuc) {
  const nhom = document.getElementById("nut-xep-loai");
  for (const m of cacMuc) {
    if (m.cpa_can_dat === null) continue;                 // đã bị hạ bằng: Xuất sắc không thể
    const nut = document.createElement("button");
    nut.className = "nut-phu";
    nut.textContent = `${m.xep_loai} ${dinhDang(m.cpa_can_dat)}`;
    nut.addEventListener("click", () => { oCpa.value = m.cpa_can_dat.toFixed(2); phanTich(); });
    nhom.appendChild(nut);
  }
}

async function phanTich() {
  const so = Number(oCpa.value.replace(",", "."));
  const hopLe = oCpa.value.trim() !== "" && so >= 0 && so <= 4;
  const tc = Number(oTc.value);
  const [thap, cao] = mucKyToi();
  const tcHopLe = Number.isInteger(tc) && tc >= thap && tc <= cao;      // quy chế: 12–24, cảnh cáo 8–14
  oCpa.classList.toggle("sai", !hopLe);
  oTc.classList.toggle("sai", !tcHopLe);
  if (!hopLe || !tcHopLe) {
    hienThongBao(oThongBao, !hopLe ? "CPA mục tiêu phải từ 0 đến 4" : `Tín chỉ tối đa kỳ tới phải từ ${thap} đến ${cao} (quy chế)`);
    return;
  }
  anThongBao(oThongBao);
  for (const nut of document.querySelectorAll("#nut-xep-loai button")) {
    nut.classList.toggle("dang-chon", nut.textContent.endsWith(so.toFixed(2)));
  }

  const soLan = ++lanGoi;
  try {
    const tham = new URLSearchParams({ cpa_muc_tieu: so, toi_da: oToiDa.value, tc_toi_da: tc, canh_cao: dangCanhCao() });
    const d = await goiApi(`/api/what-if?${tham}`);
    if (soLan === lanGoi) veKetQua(d);
  } catch (loi) {
    if (soLan === lanGoi) hienThongBao(oThongBao, loi.message);
  }
}

/* Chặng 6 bước 6c: xác suất đạt CPA mục tiêu theo mô hình (Monte Carlo trên điểm dự báo). */
function veKhaNangMl(d) {
  const khung = document.getElementById("kha-nang-ml");
  const kn = d.kha_nang_ml;
  khung.hidden = !kn;
  if (!kn) return;
  document.getElementById("kn-muc").textContent = dinhDang(d.cpa_muc_tieu);
  document.getElementById("kn-xs").textContent = `${kn.xac_suat}%`;
  const muc = kn.xac_suat >= 70 ? "khá chắc" : kn.xac_suat >= 30 ? "có thể, cần cố gắng" : "khó";
  document.getElementById("kn-mo-ta").textContent =
    `Đánh giá: ${muc}. Nếu học tiếp các môn còn lại như dự báo (không học cải thiện), CPA khi ra trường dự kiến `
    + `${dinhDang(kn.cpa_du_kien)}, 80% khả năng trong khoảng ${dinhDang(kn.cpa_thap)}–${dinhDang(kn.cpa_cao)}. `
    + "Mô hình học trên dữ liệu GIẢ LẬP, chỉ để tham khảo." + (kn.sai_so_do_that ? "" : " (Ước lượng tạm: admin cần bấm Train lại.)");
}

function veKetQua(d) {
  const ht = d.hoc_tiep, ct = d.cai_thien;
  veKyToi(d.ke_hoach_ky_toi, d.diem_chu_toi_da);
  document.getElementById("cpa-hien-tai").textContent = dinhDang(ct.cpa_hien_tai);
  document.getElementById("cpa-dich").textContent = dinhDang(d.cpa_muc_tieu);
  document.getElementById("tc-da-qua").textContent = ht.tc_da_qua;
  document.getElementById("tc-con-lai").textContent = ht.tc_con_lai;
  document.getElementById("tc-f").textContent = d.tc_bi_f;
  document.getElementById("tom-tat").textContent = ct.da_dat
    ? "đã đạt mục tiêu, chỉ cần giữ phong độ"
    : `còn thiếu ${(d.cpa_muc_tieu - ct.cpa_hien_tai).toFixed(2)}`;

  const canhBao = document.getElementById("canh-bao-ha");
  canhBao.hidden = !d.bi_ha;
  canhBao.textContent = d.bi_ha
    ? `Đã có ${d.tc_bi_f} tín chỉ từng bị F (quá 5% tổng tín chỉ): khi tốt nghiệp xếp loại bị hạ một bậc so với CPA.`
    : "";

  veKhaNangMl(d);

  // Cách 1
  const oTb = document.getElementById("tb-can");
  const moTa1 = document.getElementById("mo-ta-hoc-tiep");
  if (ht.tb_can_dat === null) {
    oTb.textContent = "—";
    moTa1.textContent = "Đã học đủ tín chỉ của chương trình.";
  } else if (!ht.kha_thi) {
    oTb.textContent = dinhDang(ht.tb_can_dat);
    moTa1.textContent = `Cần trung bình ${dinhDang(ht.tb_can_dat)} cho ${ht.tc_con_lai} tín chỉ còn lại, vượt quá 4.0 → `
      + "chỉ học tiếp thì không đạt được. Xem cách 2 hoặc hạ mục tiêu.";
  } else {
    oTb.textContent = dinhDang(Math.max(ht.tb_can_dat, 0));
    moTa1.textContent = ht.tb_can_dat <= 0
      ? `Chỉ cần qua hết ${ht.tc_con_lai} tín chỉ còn lại là đạt.`
      : `Trung bình (hệ 4) cần đạt cho ${ht.tc_con_lai} tín chỉ còn lại, tức khoảng ${ht.diem_chu_tuong_ung} mỗi môn.`;
  }

  // Cách 2
  const moTa2 = document.getElementById("mo-ta-cai-thien");
  const bang = document.getElementById("bang-cai-thien");
  const tbody = bang.querySelector("tbody");
  tbody.replaceChildren();
  if (ct.da_dat) {
    moTa2.textContent = "CPA hiện tại đã đạt mục tiêu, không cần học cải thiện.";
  } else if (!ct.cac_mon.length) {
    moTa2.textContent = `Không có môn nào học lại được lên ${d.diem_chu_toi_da} để tăng điểm.`;
  } else {
    moTa2.textContent = ct.kha_thi
      ? `Học lại ${ct.cac_mon.length} môn (${ct.tc_hoc_lai} tín chỉ, ít nhất có thể) → CPA ${dinhDang(ct.cpa_sau)}.`
      : `Học lại tất cả môn dưới ${d.diem_chu_toi_da} cũng chỉ lên được ${dinhDang(ct.cpa_sau)}: chưa đủ. `
        + "Cần kết hợp cách 1, hoặc chọn mức tối đa cao hơn.";
    for (const m of ct.cac_mon) {
      const dong = tbody.insertRow();
      const o = dong.insertCell();
      const ma = document.createElement("b");
      ma.textContent = m.ma_hp;
      o.append(ma, ` ${m.ten_hp} · ${m.so_tc} TC`);
      dong.insertCell().textContent = m.chu_hien_tai;
      dong.insertCell().textContent = `${m.chu_can_dat} (≥ ${m.diem_he_10_toi_thieu.toFixed(1)})`;
      dong.insertCell().textContent = dinhDang(m.cpa_sau);
    }
  }
  bang.hidden = !tbody.rows.length;

  // Xếp hạng
  document.getElementById("mo-ta-xep-hang").textContent = ct.xep_hang.length
    ? `Nếu học lại từng môn lên ${d.diem_chu_toi_da} (các môn khác giữ nguyên):`
    : `Mọi môn đã học đều từ ${d.diem_chu_toi_da} trở lên.`;
  const tbXh = document.querySelector("#bang-xep-hang tbody");
  tbXh.replaceChildren();
  for (const x of ct.xep_hang) {
    const dong = tbXh.insertRow();
    dong.insertCell().textContent = `${x.ma_hp} ${x.ten_hp}`;
    dong.insertCell().textContent = x.so_tc;
    dong.insertCell().textContent = x.chu_hien_tai;
    dong.insertCell().textContent = dinhDang(x.cpa_neu_hoc_lai);
    dong.insertCell().textContent = `+${dinhDang(x.tang)}`;
  }
  document.getElementById("bang-xep-hang").hidden = !ct.xep_hang.length;
}

function veMucTieu(d) {
  document.getElementById("tong-tc").textContent = d.tong_tc;
  const tbody = document.querySelector("#bang-muc-tieu tbody");
  tbody.replaceChildren();
  for (const m of d.cac_muc) {
    const dong = tbody.insertRow();
    dong.insertCell().textContent = m.xep_loai;
    dong.insertCell().textContent = dinhDang(m.cpa_can_dat);
    dong.insertCell().textContent = m.tb_can_dat === null ? "—" : dinhDang(Math.max(m.tb_can_dat, 0));
    dong.insertCell().textContent = m.diem_chu_tuong_ung ?? "—";
    const nhan = document.createElement("span");
    nhan.className = m.kha_thi ? "nhan-ok" : "nhan-an";
    nhan.textContent = m.kha_thi ? "Đạt được" : "Không thể";
    dong.insertCell().appendChild(nhan);
  }
}

/* Kế hoạch kỳ tới: bảng môn + điểm cần đạt, kết luận, bảng so sánh số môn học lại. */
function veKyToi(k, toiDa) {
  const ketLuan = document.getElementById("ket-luan-ky-toi");
  const bang = document.getElementById("bang-ky-toi");
  const tbody = bang.querySelector("tbody");
  tbody.replaceChildren();

  if (!k.co_ke_hoach) {
    ketLuan.textContent = "Không còn môn bắt buộc nào để xếp vào kỳ tới (hoặc chưa đủ điều kiện tiên quyết).";
    bang.hidden = true;
    document.getElementById("khung-so-sanh").hidden = true;
    return;
  }
  const soCaiThien = k.cac_mon.filter(m => m.loai !== "moi").length;
  const phan = `${k.cac_mon.length} môn, ${k.tc_ke_hoach} tín chỉ` + (soCaiThien ? ` (có ${soCaiThien} môn học lại)` : "");
  if (k.kha_thi) {
    ketLuan.textContent = `Học ${phan}, đạt đúng điểm cần đạt dưới đây → CPA sau kỳ ${dinhDang(k.cpa_sau)}.`
      + (k.duoi_toi_thieu ? ` Lưu ý: ${k.tc_ke_hoach} TC dưới mức tối thiểu ${k.tc_toi_thieu} TC, cần đăng ký thêm môn.` : "");
    ketLuan.className = "ket-luan ok";
  } else {
    ketLuan.textContent = `Một kỳ chưa đủ: học ${phan}, mỗi môn đạt ${toiDa} thì CPA cao nhất ${dinhDang(k.cpa_sau)}. `
      + (k.so_ky_them ? `Cần khoảng ${k.so_ky_them} kỳ nữa với mức tương tự.` : `Với mức tối đa ${toiDa}, mục tiêu này không đạt được.`);
    ketLuan.className = "ket-luan loi";
  }

  for (const m of k.cac_mon) {
    const dong = tbody.insertRow();
    const o = dong.insertCell();
    const ma = document.createElement("b");
    ma.textContent = m.ma_hp;
    o.append(ma, ` ${m.ten_hp}`);
    const loai = document.createElement("span");
    loai.className = m.loai === "moi" ? "nhan-an" : "nhan-vang";
    loai.textContent = TEN_LOAI[m.loai];
    dong.insertCell().appendChild(loai);
    dong.insertCell().textContent = m.so_tc;
    dong.insertCell().textContent = m.chu_hien_tai ?? "—";
    dong.insertCell().textContent = `${m.chu_can_dat} (≥ ${m.diem_he_10_toi_thieu.toFixed(1)})`;
  }
  bang.hidden = false;

  const khung = document.getElementById("khung-so-sanh");
  const tbSs = document.querySelector("#bang-so-sanh tbody");
  tbSs.replaceChildren();
  for (const p of k.so_sanh) {
    const dong = tbSs.insertRow();
    dong.insertCell().textContent = p.so_mon_cai_thien ? `${p.so_mon_cai_thien} môn (${p.mon_cai_thien.join(", ")})` : "Không học lại";
    dong.insertCell().textContent = p.muc_chung ?? "Không đạt";
    dong.insertCell().textContent = dinhDang(p.cpa_cao_nhat);
  }
  khung.hidden = k.so_sanh.length < 2;
}
