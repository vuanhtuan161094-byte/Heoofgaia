# Fashion Asset Factory R2

Mở Start-Factory.cmd với Python 3.11/3.12 hoặc chạy python tools/factory.py --open. Các nút bên phải tạo lại 19 món thử từ ảnh gốc ở lần mở đầu. Sau đó có thể bật tắt trong kho. Bỏ chọn món cũ trước khi chọn món cùng loại. Nên thay cả bộ eyes, iris, lashes cùng họ.

- Dạ hội ghép mắt sapphire, tóc Espresso, đầm Nocturne, áo voan Aurelia, giày và khuyên tai.
- Hoa hồng thay toàn bộ nét mặt, đầm Rosalie và bỏ áo khoác, khuyên tai.
- Phối lại ghép môi và mày của Hoa hồng với mắt sapphire và đầm xanh, bỏ voan.

Xuất trên dòng lệnh bằng python tools/factory_r2.py --out build/review-01 --export, chọn thư mục mới. Trong CI, R2/pack chứa cả các lựa chọn xung đột, R2/looks.json chỉ rõ tổ hợp. Mã tạo lại cần ảnh nguồn factory/r2 có SHA-256 trong sources.json. Các ảnh gốc ImageGen tham chiếu Master Body, không dùng AP03. R1 cung cấp đôi khuyên tai. Mốc, vùng tách và đường cong được xác định cho bộ nguồn này. Lòng trắng và phần mống mắt bị mí che được tái dựng, má hồng là lớp chuyển sắc. Hình thể chỉ đọc, chân đế bằng. Chưa duyệt mỹ thuật.

## Dùng phân vùng tại máy

Trong Tách nền, màu & che lớp, chọn từng PNG tối đa 4 triệu pixel. Không dùng khóa màu cùng lúc.

- Tinh chỉnh biên xử lý RGBA sẵn có bằng bộ lọc có hướng dẫn.
- Tách chủ thể học mẫu trên ảnh RGB có nền đồng nhất. Với nền phức tạp, nhập trimap PNG xám L cùng cỡ, 0 là nền chắc chắn, 255 là vật thể, 128 là chưa rõ. Cần ít nhất 8 pixel chắc chắn mỗi lớp. Mạng RBF học từ màu sắc, độ sáng và kết cấu, sau đó ước tính độ phủ tại mép từ màu hai phía. Nếu đã có RGBA, phải cung cấp trimap khi chọn cách này.
- Voan và thêu cần ảnh RGBA đã tách. Mạng học phân biệt chất vải với thêu. Nếu nhập trimap, 0 là voan mỏng, 255 là thêu đục, 128 là vùng cần suy ra. Hệ số độ phủ từ 24% đến 100% nhân với alpha nguồn. Kiểm tra trên nhiều nền trước khi dùng.

Đây là phân vùng có hướng dẫn trên từng ảnh. Không tự nhận dạng tất cả loại trang phục. Không dùng kết quả thử nền xanh đơn sắc để suy ra chất lượng tách tóc, ren hay voan.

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

Trong gói CI, R2/matrix.png hiển thị 32 tổ hợp từ chính atlas đã lưu. Xem R2/matrix.json theo thứ tự trái sang phải rồi xuống dòng. Ba bộ mẫu được so từng pixel với kết quả ghép PNG toàn khung. Phép so này chỉ kiểm tra cách đóng gói và ghép lớp.
