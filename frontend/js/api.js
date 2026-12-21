/* api.js — mọi trang đều dùng file này để nói chuyện với backend.
   Một chỗ duy nhất lo: gắn token, gửi request, đọc lỗi, xử lý hết hạn đăng nhập. */

const KHOA_TOKEN = "ktpmud_token";

// ---------- Token ----------
function luuToken(token) { localStorage.setItem(KHOA_TOKEN, token); }
function layToken()      { return localStorage.getItem(KHOA_TOKEN); }
function xoaToken()      { localStorage.removeItem(KHOA_TOKEN); }

// ---------- Lỗi ----------
class LoiApi extends Error {
  constructor(maTrangThai, thongBao) {
    super(thongBao);
    this.maTrangThai = maTrangThai;   // 400, 401, 403, 409, 422, 429...
  }
}

/* Backend trả "detail" theo 3 kiểu:
   - chuỗi:                 "Sai tên đăng nhập hoặc mật khẩu"
   - danh sách chuỗi:       ["XX9999: không thuộc CTĐT", ...]          (nhập điểm, 400)
   - danh sách đối tượng:   [{"loc": [...], "msg": "..."}, ...]          (Pydantic, 422) */
function docThongBaoLoi(detail) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map(d => (typeof d === "string" ? d : `${d.loc ? d.loc.at(-1) + ": " : ""}${d.msg}`)).join("\n");
  }
  return "Có lỗi xảy ra, vui lòng thử lại";
}

// ---------- Gọi API ----------
/* goiApi("/api/cpa/TEST01")                                → GET
   goiApi("/api/ket-qua", { method: "PUT", json: {...} })   → gửi JSON
   goiApi("/api/auth/dang-nhap", { method: "POST", form: {username, password} }) → gửi dạng form
   goiApi("/api/tkb/doc-file", { method: "POST", tep: formData })  → tải file lên (multipart) */
async function goiApi(duongDan, { method = "GET", json, form, tep } = {}) {
  const headers = {};
  let body;

  const token = layToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;    // "đưa vé" cho backend

  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form !== undefined) {
    body = new URLSearchParams(form);                         // username=...&password=...
  } else if (tep !== undefined) {
    body = tep;      // FormData: KHÔNG tự đặt Content-Type, trình duyệt tự thêm "multipart/form-data; boundary=..."
  }

  let phanHoi;
  try {
    phanHoi = await fetch(duongDan, { method, headers, body });
  } catch {
    throw new LoiApi(0, "Không kết nối được máy chủ. Vui lòng kiểm tra mạng hoặc thử lại sau ít phút.");
  }

  const duLieu = await phanHoi.json().catch(() => null);

  if (!phanHoi.ok) {
    // Token hết hạn / không hợp lệ khi đang ở trang cần đăng nhập → quay về trang đăng nhập
    if (phanHoi.status === 401 && token && !location.pathname.endsWith("/dang-nhap.html")) {
      xoaToken();
      location.href = "/dang-nhap.html?het-han=1";
    }
    throw new LoiApi(phanHoi.status, docThongBaoLoi(duLieu && duLieu.detail));
  }
  return duLieu;
}

// ---------- Tiện ích giao diện ----------
/* Dùng textContent (không dùng innerHTML) để chữ từ người dùng/máy chủ
   luôn hiện ra là chữ, không bao giờ bị chạy như code (chống XSS). */
function hienThongBao(oThongBao, noiDung, loai = "loi") {
  oThongBao.textContent = noiDung;
  oThongBao.className = `thong-bao ${loai}`;
}
function anThongBao(oThongBao) {
  oThongBao.textContent = "";
  oThongBao.className = "thong-bao";
}

/* Trang cần đăng nhập gọi hàm này đầu tiên. */
function yeuCauDangNhap() {
  if (!layToken()) location.href = "/dang-nhap.html";
}

function dangXuat() {
  xoaToken();
  location.href = "/dang-nhap.html";
}

/* Đếm ngược trên nút "Gửi lại mã": khóa nút trong `giay` giây (backend cũng chặn 60 giây, mã 429). */
/** Ghi hạn của mã xác thực cạnh ô nhập mã (backend: mã sống 10 phút, gửi lại sau 60 giây). */
function ghiHanMa(phut = 10) {
  const o = document.getElementById("han-ma");
  if (!o) return;
  const het = new Date(Date.now() + phut * 60000);
  const gio = het.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
  o.textContent = `Mã có hiệu lực ${phut} phút (đến ${gio}). Sau 60 giây mới bấm "Gửi lại mã" được.`;
}

const _boDemNguoc = new WeakMap();
function demNguoc(nut, giay, chuGoc) {
  if (_boDemNguoc.has(nut)) clearInterval(_boDemNguoc.get(nut));
  nut.disabled = true;
  const dongHo = setInterval(() => {
    giay -= 1;
    if (giay <= 0) {
      clearInterval(dongHo);
      _boDemNguoc.delete(nut);
      nut.disabled = false;
      nut.textContent = chuGoc;
      return;
    }
    nut.textContent = `${chuGoc} (${giay}s)`;
  }, 1000);
  _boDemNguoc.set(nut, dongHo);
  nut.textContent = `${chuGoc} (${giay}s)`;
}
