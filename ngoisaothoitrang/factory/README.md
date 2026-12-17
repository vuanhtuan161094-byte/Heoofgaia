# Fashion Asset Factory · bản thử nghiệm

Chạy từ thư mục ngoisaothoitrang, Python 3.11 hoặc 3.12. Trên Windows có thể mở Start-Factory.cmd sau khi cài Python. Công cụ chỉ lắng nghe ở máy cục bộ.

```sh
python -m pip install -r production/requirements.txt
python tools/factory.py
```

Mở http://127.0.0.1:8765 rồi chọn **Thử khuyên sapphire**. Xem vùng REF10 trên ba nền, kiểm tra lô và tải ZIP. Bản mẫu là ảnh ImageGen gốc theo REF10, hai tâm hoa đo trên nguồn 1426 × 1103. Ngưỡng alpha 4 loại nhiễu trong suốt rất nhẹ riêng của ảnh này. Hai mốc tai chỉ xác nhận phép căn hình. Chưa duyệt mỹ thuật.

## Tạo món mới

1. Chọn mã không dấu, danh mục rồi tải gói tham chiếu AI. 31 loại đã có hợp đồng trong V2. Đổi danh mục sẽ đặt lại lớp nháp. Gói ZIP chứa ảnh tham chiếu, outline, silhouette, alpha, prompt và tọa độ. Không dùng alpha cơ thể làm matte quần áo.
2. Nhập PNG riêng cho từng lớp, hoặc dùng chung nguồn với các matte xám L độc lập. Ảnh tóc phải có back và front. Khi dùng nhiều lớp, mã vai trò quyết định thứ tự Z. Để thay matte, chọn lại tệp. Để bỏ hẳn, xóa lớp rồi tạo lại.
3. Nguồn đã đúng khung REF dùng chế độ REF. Nguồn đúng canvas gốc dùng Master. Còn lại bấm từng mốc trên ảnh nguồn, xác nhận rồi biên dịch. V2 cần ít nhất 2 điểm, tỉ lệ đều và tịnh tiến, sai số tối đa 2 px. TPS cần ít nhất 3 mốc không thẳng hàng, từ 4 mốc để uốn cục bộ. Chỉ dùng khi chấp nhận biến dạng. Lưới gập hoặc cắt nguồn sẽ bị từ chối. Kiểm tra nếp vải bằng mắt.
4. Matte nguồn là PNG L cùng cỡ. Mask cắt sau khi căn là PNG L 1024 × 1536, bắt buộc cho iris. Khóa nền đơn sắc chỉ dành cho vật liệu đục, ngưỡng theo khoảng cách RGB lớn nhất. Vải voan cần alpha thật. Tùy chọn nhuộm màu ánh xạ độ sáng sang màu mới. Để trống trường che khi muốn nhìn xuyên bình thường. Khai báo tên slot thấp hơn để khoét toàn phần theo vùng alpha khác 0 của lớp trên, kể cả khi lớp trên bán trong suốt. Không khoét cơ thể.
5. Đặt họ mắt khớp với eyes, xác nhận giày đế bằng. Khai báo requires/conflicts theo ID món, cách nhau bằng dấu phẩy. Biên dịch lưu revision trong build/factory/library. Từng revision có nguồn, công thức, mask, checksum, quy tắc và PNG chuẩn. Không tự đưa vào game. Chọn một revision mỗi ID khi xuất.
6. Thử đồ kiểm tra cả tổ hợp đang chọn. Kiểm tra lô xét từng món, cặp, toàn bộ, tối đa 2048 tổ hợp theo thứ tự đó. Xem truncated để biết có cắt bớt hay không. Đây là kiểm tra luật. Kiểm tra trực quan riêng cho lỗi hở da, trùng nét và đường biên. ZIP là kho ứng viên, gồm cả lựa chọn loại trừ lẫn nhau. Game phải áp dụng compatible và occlusion.json như compose trước khi dùng. ZIP chứa cả nguồn, không phát hành nguyên gói.

## Lô, phiên bản và AI

```sh
python tools/factory.py --batch factory/sample/sapphire.json --out build/pilot-01
python -m unittest discover -s tests -v
node tests/layers.test.mjs
```

Truyền nhiều đường dẫn JSON sau --batch. Dùng thư mục đầu ra mới. Lỗi từng món được ghi trong batch.json và trả mã thoát khác 0. Thư mục candidates chứa catalog, items và atlas có offset. Chạy lại từ items/ID/inputs/job.json cùng PNG bên cạnh. UI nhập cùng lúc nhiều JSON và PNG tên duy nhất, không nhập ZIP trực tiếp. Tối đa 8 lớp mỗi món, PNG tối đa 16 triệu điểm, 64 MiB mỗi yêu cầu gồm base64, 128 revision mỗi lượt xuất web. Chia lô nếu tệp lớn. Web xử lý trong RAM. Dùng CLI cho lô lớn. Đổi VERSION trong factory_core.py khi thay thuật toán. Hãy sao lưu build/factory/library vì build bị gitignore.

Tùy chọn dùng ComfyUI đã có model cục bộ, không cần khóa API. Chỉ dùng workflow API JSON tin cậy, chạy hoàn toàn trên máy. Đặt trường image của LoadImage thành "$REFERENCE", trường text của positive prompt thành "$PROMPT". Nối ảnh tham chiếu vào nhánh điều kiện hình học và chọn ID node SaveImage, ví dụ 42. CLI gửi đến 127.0.0.1 cổng 8188. Không tự tải model hay tự chấp nhận kết quả.

```sh
python tools/factory_ai.py earrings "Sapphire and pearl" local-api.json 42 build/ai-01
```

Đầu ra gồm job.json, run.json và PNG thô. Duyệt hình và tách lớp trước khi nhập vào studio. Bộ test dùng máy chủ giả lập để kiểm tra giao thức. Chưa kiểm chứng suy luận bằng GPU. Chưa có SAM, matting thần kinh, tái tạo vải tự động, chân cao gót hoặc phân lớp tự động theo ngữ nghĩa.
