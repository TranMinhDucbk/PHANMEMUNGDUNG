/* Trang nhập điểm.
   Dữ liệu: GET /api/ket-qua/form → môn theo kỳ khuyến nghị + các lần học đã lưu.
   Lưu:     PUT /api/ket-qua      → gửi một lần mọi dòng đã chọn học kỳ (thêm hoặc sửa).
   Xóa:     DELETE /api/ket-qua/{ma_hp}/{ma_hoc_ky} → xóa ngay một lần học đã lưu. */

const oThongBao = document.getElementById("thong-bao");
const nutLuu = document.getElementById("nut-luu");
const trangThaiLuu = document.getElementById("trang-thai-luu");
let duLieu = null;          // kết quả GET /api/ket-qua/form
let coThayDoi = false;

(async () => {
  try {
    await veKhung("ket-qua", "user");      // admin vào trang này sẽ bị chuyển sang Quản trị
    await Promise.all([taiForm(), khoiTaoKyHienTai(), khoiTaoDieuKien()]);   // dang-hoc.js, dieu-kien.js
    document.getElementById("khu-form").hidden = false;
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
})();

/* Đổi kỳ hiện tại / môn đang học (dang-hoc.js) → vẽ lại bảng điểm, trừ khi đang có thay đổi chưa lưu */
window.khiDoiDangHoc = () => { if (!coThayDoi) taiForm(); };

// Học phần điều kiện (GDQP, ngoại ngữ, GDTC) tick ở khung riêng, không hiện trong bảng điểm (chốt 19/12)
const NHOM_TICK = new Set(["GDQP", "NGOAI_NGU", "GDTC"]);

async function taiForm() {
  // Giữ lại kỳ nào đang mở để vẽ lại vẫn mở
  const dangMo = new Set([...document.querySelectorAll("details.ky[open]")].map(d => d.dataset.ky));
  duLieu = await goiApi("/api/ket-qua/form");
  veForm(dangMo);
  datThayDoi(false);
}

// ---------- Vẽ form ----------
function veForm(dangMo) {
  const khung = document.getElementById("cac-ky");
  khung.replaceChildren();
  let tongMon = 0, monCoDiem = 0;

  for (const kyGoc of duLieu.cac_ky) {
    const ky = { ...kyGoc, mon: kyGoc.mon.filter(m => !NHOM_TICK.has(m.ma_nhom)) };
    if (!ky.mon.length) continue;
    const soCoDiem = ky.mon.filter(m => m.cac_lan_hoc.length > 0).length;
    tongMon += ky.mon.length;
    monCoDiem += soCoDiem;

    const khoi = document.createElement("details");
    khoi.className = "ky";
    khoi.dataset.ky = String(ky.ky);
    // Mở sẵn: kỳ đã có điểm, hoặc kỳ đang mở trước khi vẽ lại, hoặc kỳ 1 nếu chưa có gì
    khoi.open = dangMo.has(String(ky.ky)) || soCoDiem > 0 || (monCoDiem === 0 && ky.ky === 1);

    const tieuDe = document.createElement("summary");
    const ten = document.createElement("b");
    ten.textContent = ky.ky === null ? "Chưa xếp kỳ khuyến nghị" : `Kỳ ${ky.ky}`;
    const dem = document.createElement("span");
    dem.className = "dem";
    dem.textContent = `${soCoDiem}/${ky.mon.length} môn đã nhập`;
    tieuDe.append(ten, dem);
    khoi.appendChild(tieuDe);

    for (const mon of ky.mon) khoi.appendChild(veMon(mon));
    khung.appendChild(khoi);
  }
  document.getElementById("tong-ket").textContent = `${monCoDiem}/${tongMon} môn đã nhập`;
}

function veMon(mon) {
  const the = document.createElement("div");
  the.className = "mon";
  the.dataset.timKiem = `${mon.ma_hp} ${mon.ten_hp}`.toLowerCase();
  the.dataset.maHp = mon.ma_hp;

  const thongTin = document.createElement("div");
  thongTin.className = "mon-thong-tin";
  const ma = document.createElement("span");
  ma.className = "ma-hp";
  ma.textContent = mon.ma_hp;
  const ten = document.createElement("span");
  ten.className = "ten-hp";
  ten.textContent = mon.ten_hp;
  const nhan = document.createElement("span");
  nhan.className = "nhan-nho";
  nhan.textContent = [`${mon.so_tc} TC`, mon.bat_buoc ? null : "Tự chọn",
                      mon.tinh_cpa ? null : "Không tính CPA"].filter(Boolean).join(" · ");
  nhan.title = mon.ten_nhom;
  thongTin.append(ma, ten, nhan);

  const cacLan = document.createElement("div");
  cacLan.className = "cac-lan";
  // Môn chưa học: một dòng trống sẵn để nhập
  const lanHoc = mon.cac_lan_hoc.length ? mon.cac_lan_hoc : [null];
  for (const lan of lanHoc) cacLan.appendChild(veLanHoc(lan));

  const nutThem = document.createElement("button");
  nutThem.type = "button";
  nutThem.className = "nut-chu";
  nutThem.textContent = "+ Lần học lại";
  nutThem.addEventListener("click", () => { cacLan.appendChild(veLanHoc(null)); });

  the.append(thongTin, cacLan, nutThem);
  return the;
}

/* Một dòng = một lần học: [học kỳ ▾] [điểm] [Xóa].
   lan = null → dòng mới chưa lưu; lan = {ma_hoc_ky, diem} → dòng đã lưu. */
function veLanHoc(lan) {
  const dong = document.createElement("div");
  dong.className = "lan-hoc";
  if (lan) {
    dong.dataset.daLuu = lan.ma_hoc_ky;                // nhớ kỳ đã lưu (để xóa)
    dong.dataset.diemGoc = lan.diem === null ? "" : String(lan.diem);   // để biết có sửa hay không
  }

  const chonKy = document.createElement("select");
  chonKy.className = "chon-ky";
  chonKy.add(new Option("Chưa học", ""));
  for (const ma of duLieu.cac_hoc_ky) chonKy.add(new Option(tenHocKy(ma), ma));
  chonKy.value = lan ? lan.ma_hoc_ky : "";
  if (lan) chonKy.disabled = true;                     // đổi kỳ của lần đã lưu = xóa rồi thêm lại

  const oDiem = document.createElement("input");
  oDiem.className = "o-diem";
  oDiem.inputMode = "decimal";
  oDiem.placeholder = "Đang học";
  oDiem.value = lan && lan.diem !== null ? String(lan.diem) : "";
  oDiem.setAttribute("aria-label", "Điểm hệ 10");

  const nutXoa = document.createElement("button");
  nutXoa.type = "button";
  nutXoa.className = "nut-chu nut-xoa";
  nutXoa.textContent = "Xóa";
  nutXoa.addEventListener("click", () => xoaLanHoc(dong));

  for (const o of [chonKy, oDiem]) o.addEventListener("input", () => { o.classList.remove("sai"); datThayDoi(true); });
  dong.append(chonKy, oDiem, nutXoa);
  return dong;
}

// ---------- Tìm kiếm ----------
document.getElementById("tim").addEventListener("input", (e) => {
  const tu = e.target.value.trim().toLowerCase();
  for (const the of document.querySelectorAll(".mon")) the.hidden = tu && !the.dataset.timKiem.includes(tu);
  if (tu) document.querySelectorAll("details.ky").forEach(d => { d.open = true; });
});

// ---------- Theo dõi thay đổi chưa lưu ----------
function datThayDoi(co) {
  coThayDoi = co;
  nutLuu.disabled = !co;
  trangThaiLuu.textContent = co ? "Có thay đổi chưa lưu" : "Chưa có thay đổi";
  trangThaiLuu.classList.toggle("canh-bao", co);
}
window.addEventListener("beforeunload", (e) => { if (coThayDoi) e.preventDefault(); });

// ---------- Đọc form → danh sách gửi lên ----------
/* "8,5" → 8.5 ; "" → null (đang học) ; sai → undefined */
function docDiem(chu) {
  chu = chu.trim().replace(",", ".");
  if (chu === "") return null;
  if (!/^\d{1,2}(\.\d)?$/.test(chu)) return undefined;   // tối đa 1 chữ số thập phân
  const so = Number(chu);
  return so >= 0 && so <= 10 ? so : undefined;
}

function thuThapDiem() {
  const ds = [], loi = [];
  for (const the of document.querySelectorAll(".mon")) {
    const daGap = new Set();
    for (const dong of the.querySelectorAll(".lan-hoc")) {
      const chonKy = dong.querySelector(".chon-ky");
      const oDiem = dong.querySelector(".o-diem");
      if (!chonKy.value) {                                  // chưa chọn kỳ = chưa học, bỏ qua
        if (oDiem.value.trim()) { chonKy.classList.add("sai"); loi.push(`${the.dataset.maHp}: có điểm nhưng chưa chọn học kỳ`); }
        continue;
      }
      const diem = docDiem(oDiem.value);
      if (diem === undefined) { oDiem.classList.add("sai"); loi.push(`${the.dataset.maHp}: điểm phải từ 0 đến 10, tối đa 1 chữ số thập phân`); continue; }
      if (daGap.has(chonKy.value)) { chonKy.classList.add("sai"); loi.push(`${the.dataset.maHp}: hai lần học trùng học kỳ`); continue; }
      daGap.add(chonKy.value);
      // Dòng đã lưu mà điểm không đổi thì không gửi lại
      if (dong.dataset.daLuu && docDiem(dong.dataset.diemGoc) === diem) continue;
      ds.push({ ma_hp: the.dataset.maHp, ma_hoc_ky: chonKy.value, diem });
    }
  }
  return { ds, loi };
}

// ---------- Lưu ----------
nutLuu.addEventListener("click", async () => {
  anThongBao(oThongBao);
  const { ds, loi } = thuThapDiem();
  if (loi.length) { hienThongBao(oThongBao, loi.join("\n")); return; }
  if (!ds.length) { hienThongBao(oThongBao, "Không có điểm nào thay đổi (môn mới phải chọn học kỳ)."); return; }

  nutLuu.disabled = true;
  nutLuu.textContent = "Đang lưu...";
  try {
    const kq = await goiApi("/api/ket-qua", { method: "PUT", json: { diem: ds } });
    await taiForm();
    hienThongBao(oThongBao,
      `Đã lưu: ${kq.them_moi} lần học mới, ${kq.cap_nhat} lần cập nhật. CPA hiện tại: ${dinhDang(kq.cpa)} (${kq.tc_tich_luy} tín chỉ tích lũy).`, "ok");
  } catch (loiApi) {
    hienThongBao(oThongBao, loiApi.message);          // có lỗi thì backend không lưu dòng nào
    nutLuu.disabled = false;
  } finally {
    nutLuu.textContent = "Lưu bảng điểm";
  }
});

// ---------- Xóa ----------
async function xoaLanHoc(dong) {
  const the = dong.closest(".mon");
  const kyDaLuu = dong.dataset.daLuu;
  if (!kyDaLuu) {                                       // dòng mới chưa lưu: chỉ bỏ khỏi màn hình
    if (the.querySelectorAll(".lan-hoc").length > 1) dong.remove();
    else { dong.querySelector(".o-diem").value = ""; dong.querySelector(".chon-ky").value = ""; }
    return;
  }
  if (!confirm(`Xóa điểm ${the.dataset.maHp} học kỳ ${tenHocKy(kyDaLuu)}?`)) return;
  anThongBao(oThongBao);
  try {
    const kq = await goiApi(`/api/ket-qua/${encodeURIComponent(the.dataset.maHp)}/${kyDaLuu}`, { method: "DELETE" });
    if (!coThayDoi) await taiForm();                    // không có gì dở dang thì vẽ lại cho chuẩn
    else dong.remove();                                 // đang sửa dở chỗ khác: chỉ bỏ dòng này, giữ phần đang sửa
    hienThongBao(oThongBao, `Đã xóa ${kq.da_xoa}. CPA hiện tại: ${dinhDang(kq.cpa)}.`, "ok");
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
}
