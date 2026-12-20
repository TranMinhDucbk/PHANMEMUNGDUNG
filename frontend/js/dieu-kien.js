/* dieu-kien.js — Học phần điều kiện dạng TICK (người dùng chốt 19/12): Giáo dục quốc phòng, tiếng Anh, Giáo dục thể chất.
   - Trang Kết quả học tập: khung tick (khoiTaoDieuKien). GET / PUT /api/dieu-kien.
   - Trang Kế hoạch, Thời khóa biểu: dòng chú ý GDTC (veChuY / nhacGdtc).
   "Bỏ qua chú ý" nhớ trên trình duyệt THEO ĐÚNG CÂU CHỮ: số môn còn thiếu đổi thì chú ý hiện lại. */
const KHOA_BO_QUA = "ktpmud_bo_qua_chu_y";

function daBoQua(chu) {
  try { return JSON.parse(localStorage.getItem(KHOA_BO_QUA) || "[]").includes(chu); } catch { return false; }
}
function boQua(chu) {
  try {
    const ds = JSON.parse(localStorage.getItem(KHOA_BO_QUA) || "[]");
    if (!ds.includes(chu)) ds.push(chu);
    localStorage.setItem(KHOA_BO_QUA, JSON.stringify(ds.slice(-20)));
  } catch { /* trình duyệt chặn lưu: bỏ qua */ }
}

/* Dòng chú ý có nút "Bỏ qua chú ý". khung: phần tử chứa <p> và <button> (xem thoi-khoa-bieu.html). */
function veChuY(khung, chu) {
  if (!khung) return;
  const hien = Boolean(chu) && !daBoQua(chu);
  khung.hidden = !hien;
  if (!hien) return;
  khung.querySelector("p").textContent = chu;
  khung.querySelector("button").onclick = () => { boQua(chu); khung.hidden = true; };
}

async function nhacGdtc() {
  try {
    const d = await goiApi("/api/dieu-kien");
    veChuY(document.getElementById("chu-y-gdtc"), d.gdtc.chu_y ? d.gdtc.chu_y.chu : null);
  } catch { /* không chặn trang vì phần nhắc */ }
}

/* ---------- Khung tick ở trang Kết quả học tập ---------- */
let dkHienTai = null;

async function khoiTaoDieuKien() {
  document.getElementById("dk-luu").addEventListener("click", luuDieuKien);
  document.getElementById("dk-chung-chi").addEventListener("change", (e) => {
    document.getElementById("dk-ds-nn").hidden = e.target.checked;
    danhDauDoi();
  });
  document.getElementById("dk-tick-gdqp").addEventListener("click", () => {
    for (const o of document.querySelectorAll("#dk-ds-gdqp input:not(:disabled)")) o.checked = true;
    danhDauDoi();
  });
  dkHienTai = await goiApi("/api/dieu-kien");
  veDieuKien();
}

function oTick(d, nhom) {
  const nhan = document.createElement("label");
  nhan.className = "o-tick";
  const o = document.createElement("input");
  o.type = "checkbox";
  o.value = d.ma_hp;
  o.dataset.nhom = nhom;
  o.checked = d.da_qua && d.nguon !== "chung_chi";
  o.disabled = d.nguon === "diem";                          // đã có điểm đạt trong bảng điểm: không bỏ tick được ở đây
  o.addEventListener("change", danhDauDoi);
  const ma = document.createElement("b");
  ma.textContent = d.ma_hp;
  nhan.append(o, " ", ma, ` ${d.ten_hp}`);
  if (d.nguon === "diem") {
    const g = document.createElement("span");
    g.className = "nhan-nho";
    g.textContent = " (đã có điểm)";
    nhan.appendChild(g);
  }
  return nhan;
}

function veDieuKien() {
  const d = dkHienTai;
  const ve = (id, ds, nhom) => document.getElementById(id).replaceChildren(...ds.map((x) => oTick(x, nhom)));
  ve("dk-ds-gdqp", d.gdqp.mon, "gdqp");
  ve("dk-ds-nn", d.ngoai_ngu.mon, "nn");
  ve("dk-gdtc-bb", d.gdtc.bat_buoc, "gdtc");
  ve("dk-gdtc-tc", d.gdtc.tu_chon, "gdtc_tc");
  document.getElementById("dk-chung-chi").checked = d.ngoai_ngu.co_chung_chi;
  document.getElementById("dk-ds-nn").hidden = d.ngoai_ngu.co_chung_chi;
  veChuY(document.getElementById("dk-chu-y-nn"), d.ngoai_ngu.chu_y_chung_chi);
  veChuY(document.getElementById("dk-chu-y-gdtc"), d.gdtc.chu_y ? d.gdtc.chu_y.chu : null);
  document.getElementById("dk-luu").disabled = true;
  demDieuKien();
}

function demDieuKien() {
  const dem = (sel) => [...document.querySelectorAll(sel)];
  const gq = dem("#dk-ds-gdqp input");
  document.getElementById("dk-dem-gdqp").textContent = `${gq.filter((o) => o.checked).length}/${gq.length}`;
  const nn = dem("#dk-ds-nn input");
  document.getElementById("dk-dem-nn").textContent = document.getElementById("dk-chung-chi").checked
    ? "được miễn" : `${nn.filter((o) => o.checked).length}/${nn.length}`;
  document.getElementById("dk-dem-gdtc").textContent =
    `tự chọn ${dem("#dk-gdtc-tc input").filter((o) => o.checked).length}/${dkHienTai.gdtc.can_tu_chon}`;
}

function danhDauDoi() {
  demDieuKien();
  document.getElementById("dk-luu").disabled = false;
  document.getElementById("dk-trang-thai").textContent = "Có thay đổi chưa lưu";
}

async function luuDieuKien() {
  const nut = document.getElementById("dk-luu");
  const danhDau = [...document.querySelectorAll("#khung-dieu-kien input[data-nhom]")]
    .filter((o) => o.checked && !o.disabled).map((o) => o.value);
  nut.disabled = true;
  try {
    dkHienTai = await goiApi("/api/dieu-kien", { method: "PUT",
      json: { danh_dau: danhDau, co_chung_chi_nn: document.getElementById("dk-chung-chi").checked } });
    veDieuKien();
    document.getElementById("dk-trang-thai").textContent = "Đã lưu";
  } catch (loi) {
    nut.disabled = false;
    document.getElementById("dk-trang-thai").textContent = loi.message;
  }
}
