/* Trang đánh giá: tổng hợp sao, viết/sửa/xóa đánh giá của mình (sinh viên),
   danh sách đánh giá; admin thêm nút Trả lời, Ẩn/Hiện. */
const oThongBao = document.getElementById("thong-bao");
let toi = null;

(async () => {
  try {
    toi = await veKhung("danh-gia");
    if (toi.vai_tro === "user") {
      veChonSao();
      document.getElementById("khu-cua-toi").hidden = false;
      await taiCuaToi();
    } else {
      document.getElementById("ghi-chu-admin").hidden = false;
      document.querySelector(".luoi-danh-gia").classList.add("mot-cot");   // admin không có ô "đánh giá của tôi"
    }
    await taiDanhSach();
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
})();

// ---------- Tổng hợp + danh sách ----------
async function taiDanhSach() {
  const kq = await goiApi("/api/nhan-xet");
  veTongHop(kq.tong_hop);
  const ds = document.getElementById("danh-sach");
  ds.replaceChildren();
  if (kq.nhan_xet.length === 0) {
    const p = document.createElement("p");
    p.className = "phu";
    p.textContent = "Chưa có đánh giá nào.";
    ds.appendChild(p);
  }
  for (const n of kq.nhan_xet) ds.appendChild(veMotDanhGia(n));
}

function veTongHop(th) {
  document.getElementById("sao-tb").textContent = th.sao_tb === null ? "—" : th.sao_tb.toFixed(1);
  const hinh = document.getElementById("sao-tb-hinh");
  hinh.replaceChildren(veSao(Math.round(th.sao_tb || 0)));
  document.getElementById("so-danh-gia").textContent = `${th.so_luong} đánh giá`;

  // 5 thanh ngang: độ dài = tỷ lệ đánh giá ở mức sao đó
  const khung = document.getElementById("phan-bo-sao");
  khung.replaceChildren();
  for (let sao = 5; sao >= 1; sao--) {
    const so = th.theo_sao[String(sao)];
    const dong = document.createElement("div");
    dong.className = "dong-thanh";
    const nhan = document.createElement("span");
    nhan.textContent = `${sao} ★`;
    const ray = document.createElement("div");
    ray.className = "ray";
    const thanh = document.createElement("div");
    thanh.className = "thanh";
    thanh.style.width = th.so_luong ? `${(100 * so) / th.so_luong}%` : "0";
    ray.appendChild(thanh);
    const dem = document.createElement("span");
    dem.className = "so";
    dem.textContent = so;
    dong.append(nhan, ray, dem);
    khung.appendChild(dong);
  }
}

function veMotDanhGia(n) {
  const the = document.createElement("article");
  the.className = "danh-gia" + (n.dang_hien ? "" : " bi-an");

  const dau = document.createElement("div");
  dau.className = "danh-gia-dau";
  const ten = document.createElement("b");
  ten.textContent = n.ten_dang_nhap;                       // textContent: chống XSS
  const ngay = document.createElement("span");
  ngay.className = "phu";
  ngay.textContent = ngayGio(n.ngay_tao) + (n.ngay_sua ? " · đã sửa" : "");
  dau.append(ten, veSao(n.so_sao), ngay);
  if (!n.dang_hien) {
    const nhan = document.createElement("span");
    nhan.className = "nhan-an";
    nhan.textContent = "Đã ẩn";
    dau.appendChild(nhan);
  }

  const noiDung = document.createElement("p");
  noiDung.className = "noi-dung-danh-gia";
  noiDung.textContent = n.noi_dung;                        // nội dung người khác viết: luôn là chữ
  the.append(dau, noiDung);

  if (n.phan_hoi_admin) {
    const ph = document.createElement("div");
    ph.className = "phan-hoi";
    const tieuDe = document.createElement("b");
    tieuDe.textContent = `Quản trị viên trả lời · ${ngayGio(n.ngay_phan_hoi)}`;
    const chu = document.createElement("p");
    chu.textContent = n.phan_hoi_admin;
    ph.append(tieuDe, chu);
    the.appendChild(ph);
  }

  if (toi.vai_tro === "admin") the.appendChild(veNutAdmin(n));
  return the;
}

// ---------- Admin: trả lời, ẩn/hiện ----------
function veNutAdmin(n) {
  const khung = document.createElement("div");
  khung.className = "nut-admin";

  const nutAn = document.createElement("button");
  nutAn.className = "nut-phu";
  nutAn.textContent = n.dang_hien ? "Ẩn" : "Hiện lại";
  nutAn.addEventListener("click", async () => {
    try {
      await goiApi(`/api/nhan-xet/${n.ma_nhan_xet}`, { method: "PATCH", json: { dang_hien: !n.dang_hien } });
      await taiDanhSach();
    } catch (loi) { hienThongBao(oThongBao, loi.message); }
  });

  const nutTraLoi = document.createElement("button");
  nutTraLoi.className = "nut-phu";
  nutTraLoi.textContent = n.phan_hoi_admin ? "Sửa trả lời" : "Trả lời";

  const form = document.createElement("form");
  form.className = "form-tra-loi";
  form.hidden = true;
  const o = document.createElement("textarea");
  o.rows = 2;
  o.maxLength = 1000;
  o.value = n.phan_hoi_admin || "";
  o.placeholder = "Để trống rồi Lưu = gỡ câu trả lời";
  const nutLuu = document.createElement("button");
  nutLuu.className = "nut-chinh";
  nutLuu.type = "submit";
  nutLuu.textContent = "Lưu trả lời";
  form.append(o, nutLuu);

  nutTraLoi.addEventListener("click", () => { form.hidden = !form.hidden; if (!form.hidden) o.focus(); });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await goiApi(`/api/nhan-xet/${n.ma_nhan_xet}/phan-hoi`, { method: "PUT", json: { noi_dung: o.value } });
      await taiDanhSach();
    } catch (loi) { hienThongBao(oThongBao, loi.message); }
  });

  khung.append(nutTraLoi, nutAn, form);
  return khung;
}

// ---------- Sinh viên: đánh giá của tôi ----------
function veChonSao() {
  // 5 nút radio, CSS hiển thị thành ngôi sao; dùng radio để bàn phím (mũi tên) chọn được
  const khung = document.getElementById("chon-sao");
  for (let sao = 1; sao <= 5; sao++) {
    const nhan = document.createElement("label");
    nhan.title = `${sao} sao`;
    const o = document.createElement("input");
    o.type = "radio";
    o.name = "so_sao";
    o.value = sao;
    o.required = true;
    const hinh = document.createElement("span");
    hinh.textContent = "★";
    hinh.setAttribute("aria-hidden", "true");
    const chu = document.createElement("span");
    chu.className = "an-cho-mat";
    chu.textContent = `${sao} sao`;
    nhan.append(o, hinh, chu);
    khung.appendChild(nhan);
  }
  khung.addEventListener("change", toMauSao);
}

function toMauSao() {
  const chon = Number(document.querySelector("input[name=so_sao]:checked")?.value || 0);
  document.querySelectorAll("#chon-sao label").forEach((l, i) => l.classList.toggle("sang", i < chon));
}

const oNoiDung = document.getElementById("noi-dung");
oNoiDung.addEventListener("input", () => {
  document.getElementById("dem-ky-tu").textContent = `${oNoiDung.value.length}/1000`;
});

async function taiCuaToi() {
  const n = await goiApi("/api/nhan-xet/cua-toi");
  const ghiChu = document.getElementById("ghi-chu-bi-an");
  document.getElementById("nut-xoa").hidden = !n;
  document.getElementById("tieu-de-cua-toi").textContent = n ? "Đánh giá của bạn" : "Viết đánh giá";
  document.getElementById("nut-gui").textContent = n ? "Cập nhật đánh giá" : "Gửi đánh giá";
  if (n) {
    document.querySelector(`input[name=so_sao][value="${n.so_sao}"]`).checked = true;
    oNoiDung.value = n.noi_dung;
  } else {
    document.getElementById("form-danh-gia").reset();
  }
  oNoiDung.dispatchEvent(new Event("input"));
  toMauSao();
  if (n && !n.dang_hien) {
    hienThongBao(ghiChu, "Đánh giá của bạn đang bị quản trị viên ẩn, người khác không thấy.", "loi");
    ghiChu.hidden = false;
  } else {
    ghiChu.hidden = true;
  }
}

document.getElementById("form-danh-gia").addEventListener("submit", async (e) => {
  e.preventDefault();
  anThongBao(oThongBao);
  const f = e.target;
  try {
    const kq = await goiApi("/api/nhan-xet/cua-toi", {
      method: "PUT",
      json: { so_sao: Number(f.so_sao.value), noi_dung: f.noi_dung.value },
    });
    hienThongBao(oThongBao, kq.la_moi ? "Cảm ơn bạn đã đánh giá!" : "Đã cập nhật đánh giá.", "ok");
    await Promise.all([taiCuaToi(), taiDanhSach()]);
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
});

document.getElementById("nut-xoa").addEventListener("click", async () => {
  if (!confirm("Xóa đánh giá của bạn?")) return;
  try {
    await goiApi("/api/nhan-xet/cua-toi", { method: "DELETE" });
    hienThongBao(oThongBao, "Đã xóa đánh giá.", "ok");
    await Promise.all([taiCuaToi(), taiDanhSach()]);
  } catch (loi) {
    hienThongBao(oThongBao, loi.message);
  }
});
