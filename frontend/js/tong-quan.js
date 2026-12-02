/* Trang tổng quan: CPA, tín chỉ tích lũy, GPA từng kỳ (biểu đồ cột + bảng). */
const oThongBao = document.getElementById("thong-bao");

(async () => {
  try {
    const toi = await veKhung("tong-quan");
    document.getElementById("loi-chao").textContent = `Xin chào, ${toi.ten_dang_nhap}`;

    if (toi.vai_tro === "admin") {
      hienThongBao(oThongBao, "Tài khoản quản trị không có bảng điểm. Trang quản trị sẽ làm ở chặng 4b.", "ok");
      return;
    }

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
