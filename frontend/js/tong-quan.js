/* Trang tổng quan: CPA, tín chỉ tích lũy, GPA từng kỳ (biểu đồ cột + bảng); thời khóa biểu kỳ này (bước B,
   vẽ bằng veLuoiTuan / veBangLop của tkb.js). */
const oThongBao = document.getElementById("thong-bao");

(async () => {
  try {
    const toi = await veKhung("tong-quan", "user");
    document.getElementById("loi-chao").textContent = `Xin chào, ${toi.ten_dang_nhap}`;
    veTkbKyNay();                                // không chờ: lỗi TKB không làm hỏng phần điểm
    veTotNghiep();

    // Gọi 2 API cùng lúc (song song), chờ cả hai xong
    const [cpa, gpa] = await Promise.all([
      goiApi(`/api/cpa/${encodeURIComponent(toi.mssv)}`),
      goiApi(`/api/gpa/${encodeURIComponent(toi.mssv)}`),
    ]);

    if (gpa.cac_ky.length === 0) {
      document.getElementById("khu-trong").hidden = false;
      return;
    }
    document.getElementById("khu-diem").hidden = false;

    const gpaCoDiem = gpa.cac_ky.filter(k => k.gpa !== null);
    document.getElementById("cpa").textContent = dinhDang(cpa.cpa);
    document.getElementById("tc").textContent = cpa.tc_tich_luy;
    document.getElementById("so-ky").textContent = gpaCoDiem.length;
    document.getElementById("gpa-gan-nhat").textContent = gpaCoDiem.length ? dinhDang(gpaCoDiem.at(-1).gpa) : "—";

    veBang(gpa.cac_ky);
    veBieuDo(gpaCoDiem);
    // Đổi cỡ cửa sổ thì vẽ lại theo chiều rộng mới (chờ 150ms cho người dùng kéo xong)
    let hen;
    window.addEventListener("resize", () => { clearTimeout(hen); hen = setTimeout(() => veBieuDo(gpaCoDiem), 150); });
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
})();

function veBang(cacKy) {
  const tbody = document.querySelector("#bang-gpa tbody");
  for (const k of cacKy) {
    const dong = tbody.insertRow();
    dong.insertCell().textContent = tenHocKy(k.ma_hoc_ky);
    dong.insertCell().textContent = dinhDang(k.gpa);
    dong.insertCell().textContent = k.tc_dat;
  }
}

/* Biểu đồ cột vẽ bằng SVG (không dùng thư viện): trục y 0–4, mỗi kỳ một cột.
   Vẽ đúng bằng chiều rộng thật của khung (không phóng to/thu nhỏ), để chữ luôn đúng cỡ 11–12px. */
function veBieuDo(cacKy) {
  const khung = document.getElementById("bieu-do");
  khung.replaceChildren();                                   // xóa hình cũ (khi vẽ lại)
  const RONG = Math.max(280, khung.clientWidth), CAO = 220, LE_TRAI = 34, LE_DUOI = 28, LE_TREN = 18;
  const vungRong = RONG - LE_TRAI - 8, vungCao = CAO - LE_DUOI - LE_TREN;
  const y = (gpa) => LE_TREN + vungCao * (1 - gpa / 4);
  const oRong = vungRong / cacKy.length;
  const cotRong = Math.min(24, oRong * 0.5);                 // cột tối đa 24px, phần còn lại là khoảng trống

  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("width", RONG);
  svg.setAttribute("height", CAO);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Biểu đồ GPA từng học kỳ, chi tiết ở bảng bên dưới");
  const tao = (ten, thuocTinh, chu) => {
    const el = document.createElementNS(ns, ten);
    for (const [k, v] of Object.entries(thuocTinh)) el.setAttribute(k, v);
    if (chu !== undefined) el.textContent = chu;
    svg.appendChild(el);
    return el;
  };

  // Lưới ngang mảnh + nhãn trục y
  for (const muc of [0, 1, 2, 3, 4]) {
    tao("line", { x1: LE_TRAI, x2: RONG - 8, y1: y(muc), y2: y(muc), class: "luoi" });
    tao("text", { x: LE_TRAI - 8, y: y(muc) + 4, class: "nhan-truc", "text-anchor": "end" }, muc);
  }

  const chuGiai = document.getElementById("chu-giai");
  cacKy.forEach((k, i) => {
    const giua = LE_TRAI + oRong * (i + 0.5);
    const dinh = y(k.gpa), day = y(0), cao = Math.max(day - dinh, 0);
    const r = Math.min(4, cao);
    // Cột: bo tròn 4px ở đỉnh, vuông ở chân
    const x0 = giua - cotRong / 2, x1 = giua + cotRong / 2;
    tao("path", {
      class: "cot",
      d: `M${x0},${day} V${dinh + r} Q${x0},${dinh} ${x0 + r},${dinh} H${x1 - r} Q${x1},${dinh} ${x1},${dinh + r} V${day} Z`,
    });
    tao("text", { x: giua, y: CAO - 8, class: "nhan-truc", "text-anchor": "middle" }, k.ma_hoc_ky);
    // Chỉ ghi số trên cột kỳ gần nhất (ghi số mọi cột sẽ rối); còn lại xem bằng di chuột hoặc bảng
    if (i === cacKy.length - 1) {
      tao("text", { x: giua, y: dinh - 6, class: "nhan-gia-tri", "text-anchor": "middle" }, dinhDang(k.gpa));
    }
    // Vùng di chuột: cả ô, rộng hơn cột để dễ trỏ
    const vung = tao("rect", { x: giua - oRong / 2, y: LE_TREN, width: oRong, height: vungCao, class: "vung-tro" });
    vung.addEventListener("mouseenter", () => {
      chuGiai.textContent = `${tenHocKy(k.ma_hoc_ky)} · GPA ${dinhDang(k.gpa)} · ${k.tc_dat} tín chỉ đạt`;
      chuGiai.hidden = false;
    });
    vung.addEventListener("mouseleave", () => { chuGiai.hidden = true; });
  });

  khung.appendChild(svg);
}


/* ---------- Thời khóa biểu kỳ này (bước B) ----------
   Kỳ hiện tại = kỳ sinh viên chọn ở trang Kế hoạch (nhớ trên trình duyệt), không có thì theo ngày.
   Có TKB đã lưu của đúng kỳ đó → vẽ; không có thì lấy TKB đã lưu gần nhất KHÔNG muộn hơn kỳ hiện tại. */
function kyHienTaiTq() {
  let ky = null;
  try { ky = localStorage.getItem("ktpmud_ky_hien_tai"); } catch { /* bỏ qua */ }
  if (ky) return ky;
  const d = new Date(), thang = d.getMonth() + 1;
  const nam = thang >= 9 ? d.getFullYear() : d.getFullYear() - 1;
  return `${nam}${(thang >= 9 || thang === 1) ? 1 : (thang <= 6 ? 2 : 3)}`;
}

async function veTkbKyNay() {
  const moTa = document.getElementById("tq-tkb-mo-ta");
  let ds;
  try {
    ds = await goiApi("/api/tkb/da-luu");
  } catch (loi) {
    moTa.textContent = loi.message;
    return;
  }
  const ky = kyHienTaiTq();
  const t = ds.find(x => x.ma_hoc_ky === ky) || ds.find(x => x.ma_hoc_ky <= ky);
  if (!t) {
    moTa.textContent = `Chưa có thời khóa biểu ${tenHocKy(ky)}. Đăng ký xong thì tải file TKB của trường, chọn đúng lớp `
      + "đang học và lưu: các môn đó tự thành môn đang học.";
    return;
  }
  const soMon = new Set(t.lop.map(l => l.ma_hp)).size;
  document.getElementById("tq-tkb-ten").textContent = `Thời khóa biểu ${tenHocKy(t.ma_hoc_ky)}`;
  moTa.textContent = `${soMon} môn, ${t.lop.length} lớp · lưu lúc ${new Date(t.ngay_luu).toLocaleString("vi-VN")}`
    + (t.ma_hoc_ky !== ky ? ` (chưa có TKB ${tenHocKy(ky)}, đang hiện kỳ gần nhất)` : "");
  document.getElementById("tq-tkb-nut").textContent = "Cập nhật TKB";
  document.getElementById("tq-tkb-co").hidden = false;
  veLuoiTuan(document.getElementById("tq-tkb-luoi"), t.lop, [], []);
  veBangLop(document.querySelector("#tq-tkb-bang tbody"), t.lop);
}


/* ---------- Điều kiện tốt nghiệp (GET /api/dieu-kien/tot-nghiep) ---------- */
async function veTotNghiep() {
  let d;
  try {
    d = await goiApi("/api/dieu-kien/tot-nghiep");
  } catch { return; }
  document.getElementById("tn-dem").textContent = `${d.so_dat}/${d.tong} đã đạt`;
  document.getElementById("tn-ghi-chu").textContent = d.ghi_chu;
  const ds = document.getElementById("tn-ds");
  ds.replaceChildren();
  for (const x of d.dieu_kien) {
    const li = document.createElement("li");
    li.className = x.dat ? "dat" : "chua";
    const dau = document.createElement("span");
    dau.className = "dau";
    dau.textContent = x.dat ? "✓" : "!";
    dau.setAttribute("aria-label", x.dat ? "đã đạt" : "chưa đạt");
    const chu = document.createElement("div");
    const ten = document.createElement("b");
    ten.textContent = x.ten;
    const ct = document.createElement("div");
    ct.className = "chi-tiet";
    ct.textContent = x.chi_tiet;
    chu.append(ten, ct);
    li.append(dau, chu);
    ds.appendChild(li);
  }
  const h = d.ha_bang;
  document.getElementById("tn-ha-bang").textContent = h.bi_ha
    ? `Lưu ý: đã có ${h.tc_bi_f} tín chỉ từng bị F (quá ngưỡng ${String(h.nguong).replace(".", ",")}): xếp loại tốt nghiệp bị hạ một bậc.`
    : `Tín chỉ từng bị F: ${h.tc_bi_f} (ngưỡng hạ bậc xếp loại ${String(h.nguong).replace(".", ",")}).`;
  document.getElementById("khu-tot-nghiep").hidden = false;
}
