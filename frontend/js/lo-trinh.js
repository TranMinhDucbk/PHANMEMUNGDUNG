/* Tab "Lộ trình học tập" (Planner) của trang Kế hoạch học tập.
   GET  /api/ke-hoach/lua-chon  → mô đun, môn bổ trợ, kỳ bắt đầu gợi ý, giới hạn quy chế
   POST /api/ke-hoach/xem       → lộ trình để xem (tự gọi lại mỗi khi đổi tùy chọn)
   POST /api/ke-hoach           → lưu;  GET/PATCH/DELETE /api/ke-hoach/{ma} → xem, chốt, xóa kế hoạch đã lưu */
const tbLoTrinh = document.getElementById("tb-lo-trinh");
const KICH_BAN_LT = [
  { ma: "tuy_chinh", ten: "Tùy chỉnh", mo_ta: "Học đúng lộ trình khuyến nghị" },
  { ma: "ra_truong_som", ten: "Ra trường sớm", mo_ta: "Được học vượt kỳ khuyến nghị" },
  { ma: "gian_tai", ten: "Giãn tải", mo_ta: "Học đúng lộ trình, chọn ít tín chỉ mỗi kỳ" },
  { ma: "nang_cpa", ten: "Nâng CPA", mo_ta: "Kỳ hè học cải thiện môn dưới B" },
];
const LOAI_LT = {
  moi: ["Môn mới", "nhan-an"], hoc_lai_f: ["Học lại F", "nhan-do"], cai_thien: ["Cải thiện", "nhan-vang"],
  dieu_kien: ["Không tính CPA", "nhan-an"], tot_nghiep: ["Tốt nghiệp", "nhan-ok"],
};
const TRANG_THAI_LT = { da_qua: ["✓ Đã qua", "nhan-ok"], bi_f: ["✗ Bị F", "nhan-do"], dang_hoc: ["Đang học", "nhan-vang"] };
let luaChonLt = null;     // dữ liệu từ /lua-chon
let tcTheoKy = {};        // chỉnh riêng từng kỳ: {"20271": 10}
let henLt, lanGoiLt = 0, lanGoiNam = 0;
let goiYNam = null;       // kết quả gợi ý theo số năm (để nút "Áp dụng" dùng)

async function khoiTaoLoTrinh() {
  try {
    luaChonLt = await goiApi(`/api/ke-hoach/lua-chon?ky_hien_tai=${kyHienTai()}`);   // kyHienTai: ke-hoach.js
    veTuyChon();
    await Promise.all([xemLoTrinh(), taiDaLuu()]);
  } catch (loi) {
    hienThongBao(tbLoTrinh, loi.message);
  }
}

function veTuyChon() {
  const lc = luaChonLt;
  document.querySelector(".muc-chinh").textContent = `${lc.tc_toi_thieu_ky_chinh}–${lc.tc_toi_da_ky_chinh}`;
  document.querySelector(".tran-he").textContent = lc.tc_toi_da_ky_he;
  document.getElementById("lt-tc").min = lc.tc_toi_thieu_ky_chinh;
  document.getElementById("lt-tc").max = lc.tc_toi_da_ky_chinh;
  document.getElementById("lt-he").max = lc.tc_toi_da_ky_he;

  // Kịch bản: nút radio
  const khung = document.getElementById("chon-kich-ban");
  for (const kb of KICH_BAN_LT) {
    const nhan = document.createElement("label");
    nhan.className = "the-kich-ban";
    const o = document.createElement("input");
    Object.assign(o, { type: "radio", name: "lt-kich-ban", value: kb.ma, checked: kb.ma === "tuy_chinh" });
    const ten = document.createElement("b");
    ten.textContent = kb.ten;
    const mt = document.createElement("span");
    mt.textContent = kb.mo_ta;
    nhan.append(o, ten, mt);
    khung.appendChild(nhan);
  }

  veKyBatDau();

  // Mô đun
  const chonMd = document.getElementById("lt-mo-dun");
  chonMd.add(new Option("— Chưa chọn —", ""));
  for (const md of lc.mo_dun) chonMd.add(new Option(`${md.ten_mo_dun} (${md.ma_mo_dun})`, md.ma_mo_dun));
  chonMd.value = lc.ma_mo_dun || "";
  veMonMoDun();
  chonMd.addEventListener("change", veMonMoDun);

  // Bổ trợ: ô tích, tối đa 3
  const luoi = document.getElementById("lt-bo-tro");
  for (const m of lc.bo_tro) {
    const nhan = document.createElement("label");
    nhan.className = "chon-o";
    const o = document.createElement("input");
    Object.assign(o, { type: "checkbox", value: m.ma_hp, className: "o-bo-tro" });
    nhan.append(o, ` ${m.ma_hp} ${m.ten_hp} (${m.so_tc} TC)`);
    luoi.appendChild(nhan);
  }
  luoi.addEventListener("change", () => {
    const da = [...luoi.querySelectorAll(".o-bo-tro:checked")];
    document.getElementById("dem-bo-tro").textContent = `${da.length}/3`;
    for (const o of luoi.querySelectorAll(".o-bo-tro:not(:checked)")) o.disabled = da.length >= 3;
  });

  // Đổi bất cứ tùy chọn nào → xem lại lộ trình (chờ 400 ms cho gõ xong)
  const tab = document.getElementById("tab-lo-trinh");
  tab.querySelector(".luoi-tuy-chon").parentElement.addEventListener("input", (e) => {
    if (e.target.classList.contains("o-tc-ky")) return;           // ô chỉnh từng kỳ xử lý riêng
    clearTimeout(henLt);
    henLt = setTimeout(xemLoTrinh, 400);
  });
  document.getElementById("nut-luu-lo-trinh").addEventListener("click", luuLoTrinh);
  document.getElementById("nut-ap-dung-nam").addEventListener("click", apDungGoiYNam);
  document.getElementById("nut-tang-nam").addEventListener("click", () => {
    const t = goiYNam && goiYNam.kha_thi_tong.so_nam_toi_thieu;
    const chon = document.getElementById("lt-so-nam");
    if (!t) return;
    if (![...chon.options].some(o => Number(o.value) === t)) chon.add(new Option(`${String(t).replace(".", ",")} năm`, t));
    chon.value = String(t);
    xemLoTrinh();
  });
}

/* Kỳ bắt đầu: kỳ gợi ý (kỳ chính sau kỳ gần nhất có điểm / đang học — bước C) + 5 kỳ chính sau đó */
function veKyBatDau() {
  const chonKy = document.getElementById("lt-bat-dau");
  chonKy.replaceChildren();
  let ky = luaChonLt.ky_bat_dau_goi_y;
  for (let i = 0; i < 6; i++) {
    chonKy.add(new Option(tenHocKy(ky) + (i === 0 ? " (gợi ý)" : ""), ky));
    ky = ky.endsWith("1") ? ky.slice(0, 4) + "2" : `${Number(ky.slice(0, 4)) + 1}1`;
  }
}

/* Gọi lại khi đổi kỳ hiện tại hoặc thêm/bỏ môn đang học (ke-hoach.js). */
async function taiLaiLoTrinh() {
  if (!luaChonLt) return;
  try {
    luaChonLt = await goiApi(`/api/ke-hoach/lua-chon?ky_hien_tai=${kyHienTai()}`);
    veKyBatDau();
    tcTheoKy = {};
    await Promise.all([xemLoTrinh(), taiDaLuu()]);
  } catch (loi) {
    hienThongBao(tbLoTrinh, loi.message);
  }
}

function veMonMoDun() {
  const md = luaChonLt.mo_dun.find(x => x.ma_mo_dun === document.getElementById("lt-mo-dun").value);
  document.getElementById("mon-mo-dun").textContent = md
    ? md.mon.map(m => `${m.ma_hp} ${m.ten_hp}`).join(" · ")
    : "Chưa chọn: lộ trình sẽ thiếu 15 tín chỉ mô đun.";
}

/* Đọc form → thân request. Sai thì báo và trả null. */
function docTuyChon() {
  const tc = Number(document.getElementById("lt-tc").value);
  const he = Number(document.getElementById("lt-he").value);
  const lc = luaChonLt;
  const loi = [];
  if (!Number.isInteger(tc) || tc < lc.tc_toi_thieu_ky_chinh || tc > lc.tc_toi_da_ky_chinh)
    loi.push(`Tín chỉ mỗi kỳ phải từ ${lc.tc_toi_thieu_ky_chinh} đến ${lc.tc_toi_da_ky_chinh} (quy chế)`);
  if (!Number.isInteger(he) || he < 0 || he > lc.tc_toi_da_ky_he) loi.push(`Tín chỉ kỳ hè phải từ 0 đến ${lc.tc_toi_da_ky_he} (quy chế)`);
  document.getElementById("lt-tc").classList.toggle("sai", loi.some(x => x.startsWith("Tín chỉ mỗi")));
  document.getElementById("lt-he").classList.toggle("sai", loi.some(x => x.includes("hè")));
  if (loi.length) {
    hienThongBao(tbLoTrinh, loi.join("\n"));
    return null;
  }
  anThongBao(tbLoTrinh);
  return {
    kich_ban: document.querySelector("input[name=lt-kich-ban]:checked").value,
    canh_cao: dangCanhCao(),                       // ke-hoach.js
    tc_moi_ky: tc,
    tc_ky_he: he,
    tc_theo_ky: tcTheoKy,
    ma_mo_dun: document.getElementById("lt-mo-dun").value || null,
    bo_tro: [...document.querySelectorAll(".o-bo-tro:checked")].map(o => o.value),
    tot_nghiep: document.querySelector("input[name=lt-tn]:checked").value,
    ky_bat_dau: document.getElementById("lt-bat-dau").value,
    ky_hien_tai: kyHienTai(),
  };
}

async function xemLoTrinh() {
  const than = docTuyChon();
  if (!than) return;
  goiYSoNam(than);                                  // song song: có kịp số năm mong muốn không
  const soLan = ++lanGoiLt;
  try {
    const d = await goiApi("/api/ke-hoach/xem", { method: "POST", json: than });
    if (soLan === lanGoiLt) veLoTrinh(d, than);
  } catch (loi) {
    if (soLan === lanGoiLt) hienThongBao(tbLoTrinh, loi.message);
  }
}

/* "Muốn tốt nghiệp sau N năm": hỏi backend có kịp không, nên học bao nhiêu TC mỗi kỳ. */
async function goiYSoNam(than) {
  const soNam = document.getElementById("lt-so-nam").value;
  const khung = document.getElementById("goi-y-nam");
  if (!soNam) {
    khung.hidden = true;
    return;
  }
  const soLan = ++lanGoiNam;
  try {
    const cpaO = document.getElementById("lt-cpa-muc-tieu").value;
    const cpa = cpaO === "" ? null : Number(cpaO.replace(",", "."));
    if (cpa !== null && !(cpa >= 0 && cpa <= 4)) {
      hienThongBao(tbLoTrinh, "CPA mục tiêu phải từ 0 đến 4");
      return;
    }
    const d = await goiApi("/api/ke-hoach/goi-y-so-nam", { method: "POST",
      json: { ...than, so_nam: Number(soNam), cpa_muc_tieu: cpa } });
    if (soLan !== lanGoiNam) return;
    goiYNam = d;
    const nam = (x) => String(x).replace(".", ",");
    const cach = [`${d.tc_moi_ky} TC mỗi kỳ`];
    if (d.kich_ban === "ra_truong_som" && than.kich_ban !== "ra_truong_som") cach.push("chọn kịch bản Ra trường sớm (học vượt)");
    if (d.tc_ky_he > than.tc_ky_he) cach.push(`học hè ${d.tc_ky_he} TC`);
    let chu;
    if (d.kha_thi && d.som_hon_han) {
      chu = `✓ Kịp. Học mức thấp nhất (12 TC mỗi kỳ) đã tốt nghiệp ${tenHocKy(d.ky_tot_nghiep)} (${nam(d.so_nam_thuc_te)} năm), sớm hơn mong muốn.`;
    } else if (d.kha_thi) {
      chu = `✓ Kịp ${nam(d.so_nam)} năm: ${cach.join(", ")} → tốt nghiệp ${tenHocKy(d.ky_tot_nghiep)}.`;
    } else {
      chu = `✗ Không kịp ${nam(d.so_nam)} năm (hạn ${tenHocKy(d.han)}). Sớm nhất có thể: ${tenHocKy(d.ky_tot_nghiep)} `
        + `(${nam(d.so_nam_thuc_te)} năm) khi học 24 TC mỗi kỳ, ra trường sớm, học hè 8 TC.`;
    }
    document.getElementById("goi-y-nam-chu").textContent = chu;
    veKhaThi(d, nam);
    khung.className = "goi-y-nam " + (d.kha_thi_tong.kha_thi ? "ok" : "loi");
    // Đang dùng đúng cách đó rồi thì ẩn nút Áp dụng
    const dangDung = d.tc_moi_ky === than.tc_moi_ky && d.tc_ky_he === than.tc_ky_he && d.kich_ban === than.kich_ban;
    const nut = document.getElementById("nut-ap-dung-nam");
    nut.hidden = dangDung;
    nut.textContent = d.kha_thi ? "Áp dụng" : "Áp dụng phương án sớm nhất";
    khung.hidden = false;
  } catch (loi) {
    if (soLan === lanGoiNam) hienThongBao(tbLoTrinh, loi.message);
  }
}

/* Chặng 6 bước 6c: gộp "đủ tín chỉ" + "đạt CPA" → Khả thi / Bất khả thi, số năm tối thiểu, xác suất ML. */
function veKhaThi(d, nam) {
  const t = d.kha_thi_tong, c = t.cpa;
  const dong = document.getElementById("goi-y-nam-tong");
  const nut = document.getElementById("nut-tang-nam");
  const dongMl = document.getElementById("goi-y-nam-ml");
  nut.hidden = true;
  dongMl.hidden = true;
  if (!c) {                    // không đặt CPA mục tiêu: dòng trên (số năm) đã đủ
    dong.hidden = true;
    return;
  }
  const muc = c.cpa_muc_tieu.toFixed(2);
  dong.textContent = "";
  const them = (txt, dam = false) => {
    if (dam) {
      const b = document.createElement("b");
      b.textContent = txt;
      dong.appendChild(b);
    } else {
      dong.appendChild(document.createTextNode(txt));
    }
  };
  if (t.kha_thi) {
    them("✓ ");
    them("Khả thi", true);
    them(`: CPA ${muc} trong ${nam(d.so_nam)} năm`
      + (c.can_hoc_lai ? ` — cần học cải thiện ít nhất ${c.tc_hoc_lai} TC (${c.mon_hoc_lai.map(m => m.ma_hp).join(", ")}) và các môn còn lại gần như toàn A.`
                       : "."));
  } else if (t.ly_do.includes("cpa_khong_the")) {
    them("✗ ");
    them("Bất khả thi", true);
    them(`: CPA ${muc} không đạt được dù mọi môn còn lại đạt A và học cải thiện hết `
      + `(cao nhất ${c.cpa_toi_da.toFixed(2)}). Tăng số năm cũng không giúp được — hãy hạ mục tiêu.`);
  } else {
    const lyDo = [];
    if (t.ly_do.includes("khong_du_tin_chi")) lyDo.push("không học kịp đủ tín chỉ");
    if (t.ly_do.includes("cpa_can_them_thoi_gian")) lyDo.push(`phải học cải thiện thêm ${c.tc_hoc_lai} TC`);
    them("✗ ");
    them(`Bất khả thi trong ${nam(d.so_nam)} năm`, true);
    them(` (${lyDo.join(", ")}). `);
    them(`Cần tăng số năm: ít nhất ${nam(t.so_nam_toi_thieu)} năm.`, true);
    nut.textContent = `Đổi thành ${nam(t.so_nam_toi_thieu)} năm`;
    nut.hidden = false;
  }
  dong.hidden = false;
  if (c.ml) {
    dongMl.textContent = `Mô hình dự báo (dữ liệu GIẢ LẬP): nếu học tiếp như dự báo, khả năng đạt CPA ${muc} là `
      + `${c.ml.xac_suat}% (CPA dự kiến ${c.ml.cpa_du_kien.toFixed(2)}, khoảng 80%: ${c.ml.cpa_thap.toFixed(2)}–${c.ml.cpa_cao.toFixed(2)}).`
      + (c.ml.sai_so_do_that ? "" : " Ước lượng tạm: admin cần bấm Train lại.");
    dongMl.hidden = false;
  }
}

function apDungGoiYNam() {
  if (!goiYNam) return;
  document.getElementById("lt-tc").value = goiYNam.tc_moi_ky;
  document.getElementById("lt-he").value = goiYNam.tc_ky_he;
  document.querySelector(`input[name=lt-kich-ban][value=${goiYNam.kich_ban}]`).checked = true;
  tcTheoKy = {};
  xemLoTrinh();
}

/* Vẽ lộ trình. than = tùy chọn đang dùng (null khi xem kế hoạch đã lưu: chỉ đọc). */
function veLoTrinh(d, than) {
  const tomTat = document.getElementById("tom-tat-lo-trinh");
  const nutLuu = document.getElementById("nut-luu-lo-trinh");
  nutLuu.hidden = !than;
  if (than) {
    tomTat.textContent = d.ky_tot_nghiep
      ? `${d.so_ky_chinh} kỳ chính · tốt nghiệp ${tenHocKy(d.ky_tot_nghiep)} · ${d.tong_tc} tín chỉ`
      : `${d.so_ky_chinh} kỳ chính · chưa xếp hết môn, xem cảnh báo bên dưới`;
  }

  const nhac = document.getElementById("nhac-lo-trinh");
  nhac.replaceChildren();
  const themNhac = (chu, loai) => {
    const li = document.createElement("li");
    li.className = loai;
    li.textContent = chu;
    nhac.appendChild(li);
  };
  if (than) {
    for (const x of d.cho_chon) themNhac(x, "nhac-vang");
    if (d.canh_cao) themNhac(`Đang bị cảnh cáo học vụ: kỳ đầu (${tenHocKy(d.cac_ky[0]?.ma_hoc_ky || "")}) tối đa ${luaChonLt.tc_toi_da_canh_cao} TC; các kỳ sau giả định đã hết cảnh cáo.`, "nhac-vang");
    for (const x of d.chua_xep) themNhac(`${x.ma_hp} ${x.ten_hp}: ${x.ly_do}`, "nhac-do");
    // d.canh_bao (kỳ vẫn dưới tối thiểu sau khi đã tự bù) không hiện: hệ thống tự xếp, không bắt sinh viên làm thêm
    if (than.kich_ban === "nang_cpa" && than.tc_ky_he === 0) themNhac("Kịch bản nâng CPA: chọn số tín chỉ kỳ hè > 0 để xếp học cải thiện", "nhac-vang");
    for (const x of d.ghi_chu) themNhac(x, "nhac-xam");
  }
  // Điều kiện GDTC (chốt 19/12): chưa đủ học phần tự chọn → chú ý + "Bỏ qua chú ý" (dieu-kien.js)
  veChuY(document.getElementById("chu-y-gdtc-lt"), than && d.chu_y_gdtc ? d.chu_y_gdtc.chu : null);

  const khung = document.getElementById("dong-thoi-gian");
  khung.replaceChildren();
  for (const k of d.cac_ky) {
    const the = document.createElement("div");
    the.className = "ky-lo-trinh" + (k.la_he ? " ky-he" : "");
    const dau = document.createElement("div");
    dau.className = "ky-lo-trinh-dau";
    const ten = document.createElement("b");
    ten.textContent = tenHocKy(k.ma_hoc_ky);
    const tc = document.createElement("span");
    tc.className = "dem";
    tc.textContent = `${k.tong_tc} TC`;
    dau.append(ten, tc);
    if (k.nhan_xet) {
      // Nhận xét độ khó của kỳ (mô hình K-Means, chặng 6): chỉ để tham khảo, không đổi lịch
      const nx = document.createElement("span");
      nx.className = { qua_suc: "nhan-do", an_toan: "nhan-ok", qua_de: "nhan-vang" }[k.nhan_xet.loai];
      nx.textContent = k.nhan_xet.chu;
      nx.title = `Độ khó trung bình ${k.nhan_xet.do_kho_tb.toFixed(1)}/5 (theo tín chỉ), ${k.nhan_xet.so_mon_kho} môn Khó/Rất khó`;
      dau.appendChild(nx);
    }
    if (than) {
      // Chỉnh riêng số tín chỉ tối đa của kỳ này
      const nhan = document.createElement("label");
      nhan.className = "chinh-ky";
      const o = document.createElement("input");
      const mac = k.la_he ? than.tc_ky_he : than.tc_moi_ky;
      // Mức quy chế của kỳ này: hè 0–8; kỳ đầu khi cảnh cáo 8–14; còn lại 12–24
      const tran = k.la_he ? luaChonLt.tc_toi_da_ky_he
        : (k.toi_thieu === luaChonLt.tc_toi_thieu_canh_cao ? luaChonLt.tc_toi_da_canh_cao : luaChonLt.tc_toi_da_ky_chinh);
      Object.assign(o, { type: "number", min: k.toi_thieu, max: tran, className: "o-tc-ky",
                         value: tcTheoKy[k.ma_hoc_ky] ?? Math.min(mac, tran) });
      o.title = `Quy chế: ${k.toi_thieu}–${tran} tín chỉ`;
      o.setAttribute("aria-label", `Tín chỉ tối đa ${tenHocKy(k.ma_hoc_ky)}`);
      o.addEventListener("change", () => {
        const v = Number(o.value);
        if (!Number.isInteger(v) || v < k.toi_thieu || v > tran) {
          o.classList.add("sai");
          hienThongBao(tbLoTrinh, `${tenHocKy(k.ma_hoc_ky)}: số tín chỉ phải từ ${k.toi_thieu} đến ${tran} (quy chế)`);
          return;
        }
        if (v === Math.min(mac, tran)) delete tcTheoKy[k.ma_hoc_ky]; else tcTheoKy[k.ma_hoc_ky] = v;
        xemLoTrinh();
      });
      nhan.append("tối đa ", o);
      dau.appendChild(nhan);
    }
    the.appendChild(dau);
    const ds = document.createElement("ul");
    for (const m of k.mon) {
      const li = document.createElement("li");
      const ma = document.createElement("b");
      ma.textContent = m.ma_hp;
      const ten = document.createElement("span");
      ten.className = "ten-mon";
      ten.textContent = m.ten_hp;
      li.append(ma, ten);
      const so = document.createElement("span");
      so.className = "dem";
      so.textContent = `${m.so_tc} TC`;
      li.appendChild(so);
      if (m.do_kho) {
        const dk = document.createElement("span");
        dk.className = `nhan-kho nhan-kho-${m.do_kho.muc}`;
        dk.textContent = m.do_kho.ten + (m.do_kho.do_tin_cay === "thap" ? "?" : "");
        dk.title = m.do_kho.do_tin_cay === "thap"
          ? "Chưa đủ dữ liệu điểm của môn này: tạm xếp mức Vừa"
          : `Độ khó ${m.do_kho.muc}/5 (mô hình K-Means)`;
        li.appendChild(dk);
      }
      if (m.trang_thai && m.trang_thai !== "chua_hoc") {
        // Kế hoạch đã lưu: đối chiếu với điểm hiện tại
        const [chu, lop] = TRANG_THAI_LT[m.trang_thai];
        const nhanTt = document.createElement("span");
        nhanTt.className = lop;
        nhanTt.textContent = chu + (m.diem_chu && m.trang_thai === "da_qua" ? ` ${m.diem_chu}` : "")
          + (m.ky_thuc_te && m.ky_thuc_te !== k.ma_hoc_ky ? ` · ${tenHocKy(m.ky_thuc_te)}` : "");
        li.appendChild(nhanTt);
      }
      if (m.trai_ky) {
        const nt = document.createElement("span");
        nt.className = "nhan-vang";
        nt.textContent = "Lớp trái kỳ";
        nt.title = "Kỳ khuyến nghị " + m.ky_khuyen_nghi + ": thường mở kỳ khác; xếp vào đây cho đủ tín chỉ tối thiểu (lớp học lại / lớp trái kỳ)";
        li.appendChild(nt);
      } else if (m.hoc_vuot) {
        const nv = document.createElement("span");
        nv.className = "nhan-vang";
        nv.textContent = "Học vượt";
        nv.title = `Kỳ khuyến nghị ${m.ky_khuyen_nghi}; xếp sớm cho đủ tín chỉ tối thiểu`;
        li.appendChild(nv);
      }
      if (m.loai && m.loai !== "moi") {
        const [chu, lop] = LOAI_LT[m.loai];
        const nhanLoai = document.createElement("span");
        nhanLoai.className = lop;
        nhanLoai.textContent = chu;
        li.appendChild(nhanLoai);
      }
      ds.appendChild(li);
    }
    the.appendChild(ds);
    khung.appendChild(the);
  }
  const ghiChu = document.getElementById("ghi-chu-do-kho");
  if (ghiChu) {
    ghiChu.hidden = !d.do_kho;
    ghiChu.textContent = d.do_kho ? d.do_kho.ghi_chu : "";
  }
}

async function luuLoTrinh() {
  const than = docTuyChon();
  if (!than) return;
  const nut = document.getElementById("nut-luu-lo-trinh");
  nut.disabled = true;
  try {
    const d = await goiApi("/api/ke-hoach", { method: "POST", json: than });
    hienThongBao(tbLoTrinh, `Đã lưu kế hoạch #${d.ma_ke_hoach}.`, "ok");
    await taiDaLuu();
  } catch (loi) {
    hienThongBao(tbLoTrinh, loi.message);
  } finally {
    nut.disabled = false;
  }
}

async function taiDaLuu() {
  const ds = await goiApi("/api/ke-hoach");
  document.getElementById("mo-ta-da-luu").textContent = ds.length
    ? `${ds.length}/10 kế hoạch. Chốt một kế hoạch để dùng làm lộ trình chính.`
    : "Chưa lưu kế hoạch nào. Chỉnh tùy chọn ở trên rồi bấm \"Lưu kế hoạch\".";
  const bang = document.getElementById("bang-da-luu");
  bang.hidden = !ds.length;
  const tbody = bang.querySelector("tbody");
  tbody.replaceChildren();
  for (const k of ds) {
    const dong = tbody.insertRow();
    dong.insertCell().textContent = k.ma_ke_hoach;
    const o = dong.insertCell();
    o.textContent = (KICH_BAN_LT.find(x => x.ma === k.kich_ban) || {}).ten || k.kich_ban;
    if (k.da_chot) {
      const nhan = document.createElement("span");
      nhan.className = "nhan-ok";
      nhan.textContent = "Đã chốt";
      o.append(" ", nhan);
    }
    dong.insertCell().textContent = ngayGio(k.ngay_tao);
    dong.insertCell().textContent = k.so_mon;
    dong.insertCell().textContent = k.tong_tc;
    dong.insertCell().textContent = k.ky_cuoi ? tenHocKy(k.ky_cuoi) : "—";
    const nut = dong.insertCell();
    nut.className = "nut-dong";
    const tao = (chu, viec, lop = "nut-chu") => {
      const b = document.createElement("button");
      b.className = lop;
      b.textContent = chu;
      b.addEventListener("click", viec);
      nut.appendChild(b);
    };
    tao("Xem", () => xemDaLuu(k.ma_ke_hoach));
    if (!k.da_chot) tao("Chốt", () => chotKeHoach(k.ma_ke_hoach));
    tao("Xóa", () => xoaKeHoach(k.ma_ke_hoach), "nut-chu nut-xoa");
  }
}

async function xemDaLuu(ma) {
  try {
    const d = await goiApi(`/api/ke-hoach/${ma}`);
    veLoTrinh(d, null);
    const t = d.tom_tat;
    const tomTat = document.getElementById("tom-tat-lo-trinh");
    tomTat.replaceChildren(`Kế hoạch #${ma} đã lưu (chỉ xem) · đã qua ${t.da_qua}/${t.tong} môn`
      + (t.dang_hoc ? `, đang học ${t.dang_hoc}` : "") + ". ");
    // Cảnh báo kế hoạch đã cũ so với điểm hiện tại
    const nhac = document.getElementById("nhac-lo-trinh");
    if (t.nen_lap_lai) {
      const li = document.createElement("li");
      li.className = "nhac-do";
      const ly_do = [];
      if (t.bi_f) ly_do.push(`${t.bi_f} môn bị F`);
      if (t.bo_lo.length) ly_do.push(`${t.bo_lo.length} môn chưa học dù đã qua kỳ dự kiến (${t.bo_lo.join(", ")})`);
      li.textContent = `Kế hoạch đã cũ: ${ly_do.join("; ")}. Nên lập lại lộ trình mới ở trên rồi lưu.`;
      nhac.appendChild(li);
    }
    const ve = document.createElement("button");
    ve.className = "nut-chu";
    ve.textContent = "← Về lộ trình đang chỉnh";
    ve.addEventListener("click", xemLoTrinh);
    tomTat.appendChild(ve);
    document.getElementById("dong-thoi-gian").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (loi) {
    hienThongBao(tbLoTrinh, loi.message);
  }
}

async function chotKeHoach(ma) {
  try {
    await goiApi(`/api/ke-hoach/${ma}/chot`, { method: "PATCH" });
    hienThongBao(tbLoTrinh, `Đã chốt kế hoạch #${ma}.`, "ok");
    await taiDaLuu();
  } catch (loi) {
    hienThongBao(tbLoTrinh, loi.message);
  }
}

async function xoaKeHoach(ma) {
  if (!confirm(`Xóa kế hoạch #${ma}?`)) return;
  try {
    await goiApi(`/api/ke-hoach/${ma}`, { method: "DELETE" });
    hienThongBao(tbLoTrinh, `Đã xóa kế hoạch #${ma}.`, "ok");
    await taiDaLuu();
  } catch (loi) {
    hienThongBao(tbLoTrinh, loi.message);
  }
}
