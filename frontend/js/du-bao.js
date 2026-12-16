/* Tab "Dự báo" (chặng 6 bước 6b): GET /api/du-bao → điểm dự báo từng môn còn lại + CPA dự kiến khi ra trường.
   Mô hình hồi quy học trên dữ liệu GIẢ LẬP: luôn hiện ghi chú đó. Tải lại mỗi lần mở tab
   (điểm / môn đang học có thể vừa đổi ở tab khác). */
const TRANG_THAI_DB = { dang_hoc: "đang học", hoc_lai: "học lại" };
let dangTaiDuBao = false;

function khoiTaoDuBao() {
  taiDuBao();
  document.getElementById("nut-tab-du-bao").addEventListener("click", taiDuBao);
}

async function taiDuBao() {
  if (dangTaiDuBao) return;
  dangTaiDuBao = true;
  const oTb = document.getElementById("db-thong-bao");
  anThongBao(oTb);
  try {
    veDuBao(await goiApi("/api/du-bao"));
  } catch (loi) {
    hienThongBao(oTb, loi.message);
  } finally {
    document.getElementById("db-dang-tai").hidden = true;
    dangTaiDuBao = false;
  }
}

function soCpa(x) {
  return x === null || x === undefined ? "—" : x.toFixed(2);
}

function veDuBao(kq) {
  const chinh = document.getElementById("db-chinh");
  const trong = document.getElementById("db-trong");
  if (!kq.co_mo_hinh || !kq.du_du_lieu) {
    chinh.hidden = true;
    trong.hidden = false;
    if (!kq.co_mo_hinh) {
      document.getElementById("db-trong-ten").textContent = "Chưa có mô hình";
      document.getElementById("db-trong-chu").textContent =
        "Quản trị viên chưa huấn luyện mô hình dự báo. Các chức năng khác vẫn dùng bình thường.";
    }
    return;
  }
  trong.hidden = true;
  chinh.hidden = false;

  document.getElementById("db-cpa-ht").textContent = soCpa(kq.cpa_hien_tai);
  document.getElementById("db-cpa-dk").textContent = soCpa(kq.cpa_du_kien);
  document.getElementById("db-tom-tat").textContent =
    `${kq.tc_tich_luy_hien_tai} → ${kq.tc_tich_luy_du_kien} tín chỉ tích lũy`;
  document.getElementById("db-khoang").textContent = `${soCpa(kq.cpa_thap)} – ${soCpa(kq.cpa_cao)}`;
  document.getElementById("db-xep-loai").textContent =
    (kq.xep_loai_du_kien || "Chưa đủ điều kiện") + (kq.bi_ha ? " (bị hạ)" : "");
  document.getElementById("db-so-mon").textContent = kq.cac_mon.length;
  document.getElementById("db-nguy-co").textContent = kq.so_mon_nguy_co;
  document.getElementById("db-mae").textContent = kq.mo_hinh.mae.toFixed(2);

  const luuY = [];
  if (kq.tc_con_thieu > 0) {
    luuY.push(`Còn ${kq.tc_con_thieu} tín chỉ chưa dự báo được (môn tự chọn chưa biết học môn nào`
      + (kq.chua_chon_mo_dun ? ", chưa chọn mô đun ở tab Lộ trình" : "") + ").");
  }
  luuY.push("CPA dự kiến và khoảng 80% lấy từ 2.000 lần mô phỏng điểm các môn còn lại quanh điểm dự báo"
    + " (sai số đo trên sinh viên không có trong dữ liệu học).");
  if (!kq.mo_hinh.sai_so_do_that) luuY.push("Ước lượng tạm: admin cần bấm Train lại.");
  document.getElementById("db-luu-y").textContent = luuY.join(" ");

  const than = document.querySelector("#bang-du-bao tbody");
  than.replaceChildren();
  for (const m of kq.cac_mon) {
    const tr = document.createElement("tr");
    if (m.nguy_co) tr.className = "nguy-co";

    const tdMon = document.createElement("td");
    const ma = document.createElement("span");
    ma.className = "ma-mon";
    ma.textContent = m.ma_hp;
    tdMon.append(ma, m.ten_hp);
    if (TRANG_THAI_DB[m.trang_thai]) {
      const tt = document.createElement("span");
      tt.className = "nhan-nho trang-thai";
      tt.textContent = `(${TRANG_THAI_DB[m.trang_thai]})`;
      tdMon.appendChild(tt);
    }

    const tdKho = document.createElement("td");
    if (m.do_kho) {
      const dk = document.createElement("span");
      dk.className = `nhan-kho nhan-kho-${m.do_kho.muc}`;
      dk.textContent = m.do_kho.ten + (m.do_kho.do_tin_cay === "thap" ? "?" : "");
      tdKho.appendChild(dk);
    }

    const o = (chu) => { const td = document.createElement("td"); td.textContent = chu; return td; };
    tr.append(tdMon, o(m.ky ?? "—"), o(m.so_tc), tdKho,
              o(`${m.diem.toFixed(1)} (${m.diem_chu})`), o(`${m.thap.toFixed(1)} – ${m.cao.toFixed(1)}`));
    than.appendChild(tr);
  }

  const ngay = kq.mo_hinh.ngay_huan_luyen ? new Date(kq.mo_hinh.ngay_huan_luyen).toLocaleDateString("vi-VN") : "—";
  document.getElementById("db-mo-hinh").textContent =
    `Mô hình: ${kq.mo_hinh.thuat_toan}, huấn luyện ngày ${ngay}. ${kq.mo_hinh.ghi_chu}`;
}
