
# CHANGELOG

## VN30 Liquidity Radar

Tài liệu ghi nhận các thay đổi quan trọng trong
quá trình phát triển, nâng cấp và kiểm thử dự án.

Quy ước quản lý phiên bản tham khảo Semantic
Versioning 2.0.0 theo cấu trúc MAJOR.MINOR.PATCH.

---

## [1.0.0] - 2026-12-01

### Academic Release

Phiên bản phục vụ nghiệm thu đồ án, tập trung
vào phân tích thanh khoản cổ phiếu VN30,
tính tái lập và chất lượng phần mềm.

### Added - Chức năng bổ sung

#### Data Integration

- Tích hợp SSI FastConnect API.
- Thu thập dữ liệu sổ lệnh cổ phiếu VN30.
- Hỗ trợ kết nối WebSocket.
- Hỗ trợ truy xuất dữ liệu qua REST API.
- Lưu trữ dữ liệu sự kiện dạng JSONL.
- Lưu trữ dữ liệu chuẩn hóa trong SQLite.
- Ghi nhận nguồn dữ liệu và thời gian thu thập.
- Ghi nhận các bản tin không hợp lệ.
- Hỗ trợ nhập lại dữ liệu lịch sử từ JSONL.

#### Financial Analytics

- Tính chênh lệch giá mua và bán.
- Tính chênh lệch giá tương đối theo basis point.
- Tính Order Book Imbalance (OBI).
- Tính OBI có trọng số.
- Tính độ sâu sổ lệnh.
- Tính giá trị độ sâu sổ lệnh.
- Mô phỏng trượt giá khi thực hiện lệnh.
- Mô phỏng tỷ lệ khớp lệnh.
- Hỗ trợ mô phỏng chiều mua và chiều bán.
- Phân loại trạng thái thanh khoản.
- Xếp hạng thanh khoản cổ phiếu trên dashboard.

#### Liquidity Score V2

- Áp dụng hàm sigmoid để chuẩn hóa điểm.
- Sử dụng các ngưỡng hiệu chỉnh P10 và P90.
- Chuẩn hóa điểm độ sâu bằng logarit.
- Kết hợp ba thành phần thanh khoản:
  - Spread Score: 45%.
  - Depth Score: 45%.
  - Execution Score: 10%.
- Giới hạn điểm trong khoảng từ 0 đến 100.
- Kiểm tra tính hợp lệ của dữ liệu đầu vào.
- Ghi nhận mức độ đầy đủ của thành phần điểm.
- Không tự phân bổ lại trọng số mặc định
  khi thiếu thành phần cần thiết.
- Hỗ trợ bật hoặc tắt mô hình điểm thanh khoản.

#### Historical Analytics

- Phân tích thanh khoản theo thời gian.
- Tổng hợp dữ liệu theo khung 5 phút.
- So sánh với các phiên giao dịch lịch sử.
- So sánh các chỉ tiêu tại cùng khung giờ.
- Theo dõi mức độ đầy đủ của dữ liệu.
- Không nội suy dữ liệu thị trường bị thiếu.
- Hỗ trợ đánh giá sự thay đổi của thanh khoản
  giữa các phiên giao dịch.

#### Model Validation

- Phân chia dữ liệu hiệu chỉnh và đánh giá
  theo trình tự thời gian.
- Phân tích tương quan thứ hạng Spearman.
- Đánh giá mối liên hệ giữa điểm thanh khoản
  và khả năng thực hiện lệnh mô phỏng.
- So sánh các cấu hình mô hình.
- Phân tích độ nhạy của trọng số.
- Phân tích tỷ lệ khớp lệnh.
- Phân tích chi phí trượt giá.
- Xuất kết quả kiểm chứng dưới dạng CSV.

#### Dashboard

- Thiết kế giao diện theo phong cách
  Financial Terminal.
- Sử dụng giao diện tối với tông xanh navy.
- Chuẩn hóa thuật ngữ tài chính tiếng Việt.
- Hiển thị các chỉ tiêu thanh khoản tổng hợp.
- Hiển thị bản đồ nhiệt cổ phiếu VN30.
- Hiển thị bảng xếp hạng thanh khoản.
- Hiển thị phân bố trạng thái thanh khoản.
- Hiển thị biểu đồ diễn biến trong phiên.
- Hỗ trợ lựa chọn cổ phiếu để phân tích.
- Hiển thị thông tin sổ lệnh.
- Hỗ trợ mô phỏng thực hiện lệnh.
- Bổ sung hướng dẫn hiểu điểm thanh khoản.
- Bổ sung nội dung phương pháp và giới hạn dữ liệu.

Dashboard gồm năm nhóm chức năng:

1. Tổng quan thị trường.
2. Phân tích cổ phiếu.
3. Xu hướng thanh khoản.
4. Hiểu điểm thanh khoản.
5. Phương pháp và dữ liệu.

#### Documentation

Bổ sung và hoàn thiện các tài liệu:

- README.md
- DATA_DICTIONARY.md
- TEST_REPORT.md
- CHANGELOG.md
- requirements.txt
- requirements-lock.txt
- .env.example
- .gitignore

#### Deployment and Reproducibility

- Hỗ trợ cài đặt trong Python Virtual Environment.
- Quản lý danh sách thư viện cần thiết.
- Cố định phiên bản thư viện đã cài đặt.
- Bổ sung setup.bat để hỗ trợ cài đặt.
- Bổ sung run_dashboard.bat để khởi động ứng dụng.
- Hỗ trợ kiểm tra xung đột thư viện.
- Tách thông tin xác thực khỏi mã nguồn.

### Changed - Thay đổi

#### Data Provider

- Chuyển nguồn dữ liệu vận hành từ kiến trúc
  dự kiến sử dụng VPBankS NEO API sang
  SSI FastConnect API.
- Cập nhật pipeline phù hợp với cấu trúc
  dữ liệu SSI Quote.
- Cập nhật cơ chế xác thực và REST Client.
- Thay thế các test NEO không còn tương thích
  bằng bộ kiểm thử SSI tương ứng.

#### Financial Model

- Chuyển từ phương pháp chấm điểm tuyến tính V1
  sang mô hình chuẩn hóa sigmoid V2.
- Duy trì trọng số mặc định 45%-45%-10%.
- Sử dụng các ngưỡng hiệu chỉnh thực nghiệm.
- Giữ OBI là chỉ tiêu phân tích độc lập,
  không trực tiếp đưa vào điểm thanh khoản.
- Phân biệt điểm thanh khoản với tín hiệu
  dự báo giá cổ phiếu.

#### User Experience

- Tổ chức lại các nhóm chức năng dashboard.
- Tăng khả năng quan sát nhanh tình trạng thị trường.
- Cải thiện cách trình bày các chỉ tiêu tài chính.
- Giảm nội dung kỹ thuật không cần thiết
  trên trang tổng quan.
- Chuyển nội dung chuyên sâu sang phần phương pháp.
- Bổ sung giải thích ý nghĩa điểm thanh khoản
  theo góc nhìn nhà đầu tư.

#### Testing

- Mở rộng bộ kiểm thử Finance Engine.
- Cập nhật bộ kiểm thử SSI Pipeline.
- Xây dựng bộ kiểm thử SSI Authentication.
- Xây dựng bộ kiểm thử SSI REST Client.
- Xây dựng bộ kiểm thử Liquidity Score V2.
- Sử dụng Mock cho các yêu cầu API.
- Sử dụng SQLite tạm thời trong các test lưu trữ.

### Fixed - Lỗi đã xử lý

#### Slippage DataFrame

Khắc phục lỗi lặp tiền tố trong tên cột:

    slippage_slippage_bps

Chuẩn hóa tên cột đầu ra thành:

    slippage_bps

Duy trì alias tương thích với mã nguồn cũ.

Kết quả kiểm thử:

    52/52 Finance Engine tests PASSED

#### SSI Pipeline Tests

- Cập nhật kỳ vọng theo Liquidity Score V2.
- Kiểm tra cả chế độ bật và tắt mô hình điểm.
- Bổ sung các trường hợp dữ liệu thiếu.
- Bổ sung các trường hợp sổ lệnh không hợp lệ.
- Bổ sung kiểm thử hệ số điều chỉnh giá.
- Bổ sung kiểm thử lưu trữ SQLite.

Kết quả:

    9/9 SSI Pipeline tests PASSED

#### Authentication Tests

Thay thế các test tham chiếu module NEO
không còn tồn tại bằng bộ kiểm thử SSI.

Kết quả:

    15/15 SSI Authentication tests PASSED

#### REST Client Tests

Cập nhật bộ kiểm thử theo các endpoint SSI
được triển khai trong mã nguồn hiện hành.

Kết quả:

    20/20 SSI REST Client tests PASSED

#### Analytics Tests

Thay thế bộ kiểm thử không còn tương thích
bằng bộ kiểm thử chuyên biệt Liquidity Score V2.

Kết quả:

    39/39 Liquidity Score V2 tests PASSED

Các test Analytics cũ được sao lưu.
Việc thay thế bộ test không đồng nghĩa với
khôi phục toàn bộ chức năng Analytics cũ.

#### Dependency Compatibility

- Xử lý xung đột giữa pyOpenSSL và cryptography
  trong môi trường Python đã kiểm tra.
- Sử dụng Virtual Environment riêng cho dự án.
- Bổ sung requirements-lock.txt để hỗ trợ
  tái lập môi trường cài đặt.

### Security - Bảo mật

- Không lưu API Key và API Secret trực tiếp
  trong mã nguồn.
- Sử dụng biến môi trường cho thông tin xác thực.
- Cung cấp .env.example không chứa thông tin thật.
- Cấu hình .gitignore để loại trừ các file nhạy cảm.
- Sử dụng REST Client chỉ đọc dữ liệu thị trường.
- Giới hạn endpoint được phép truy cập.
- Không tự động chuyển hướng HTTP.
- Giới hạn số lần thử lại khi gặp lỗi xác thực.
- Kiểm thử thông báo lỗi để hạn chế tiết lộ
  thông tin xác thực trong các tình huống mô phỏng.
- Không triển khai chức năng đặt lệnh giao dịch thật.

Lưu ý: các biện pháp trên không thay thế
hoạt động kiểm toán bảo mật toàn diện.

### Testing Results

Kết quả kiểm thử ghi nhận ngày 01/12/2026:

| Module | Passed | Failed |
|---|---:|---:|
| Finance Engine | 52 | 0 |
| Liquidity Score V2 | 39 | 0 |
| SSI REST Client | 20 | 0 |
| SSI Authentication | 15 | 0 |
| SSI Pipeline | 9 | 0 |
| Data Collector | 1 | 0 |
| Total | 136 | 0 |

Môi trường kiểm thử:

- Windows.
- Python 3.12.4.
- pytest 9.2.0.
- Virtual Environment.

Kết quả terminal:

    collected 136 items
    136 passed in 1.47s

Tỷ lệ thành công:

    100%

Chi tiết được trình bày trong TEST_REPORT.md.

Tỷ lệ PASS không đồng nghĩa với độ bao phủ
mã nguồn 100% hoặc không còn lỗi phần mềm.

### Known Limitations - Giới hạn hiện tại

#### Market Data

- Dữ liệu sổ lệnh giới hạn ở ba mức giá mua
  và ba mức giá bán.
- Không đại diện toàn bộ độ sâu thị trường.
- Dữ liệu lịch sử có một số khoảng thời gian thiếu.
- Không tự tạo dữ liệu thay thế dữ liệu thị trường thiếu.
- Chưa xác minh đầy đủ đơn vị giá và khối lượng
  với tài liệu chính thức của nhà cung cấp.
- Dữ liệu giao dịch khớp lệnh và dòng vốn ngoại
  chưa được tích hợp đầy đủ vào pipeline hiện hành.

#### Financial Model

- Liquidity Score V2 là mô hình thực nghiệm.
- Trọng số và ngưỡng hiệu chỉnh còn mang tính
  nghiên cứu.
- Số phiên giao dịch dùng để kiểm chứng còn hạn chế.
- Phiên đánh giá chưa độc lập hoàn toàn với
  quá trình nghiên cứu mô hình.
- Mô phỏng thực hiện lệnh không phản ánh đầy đủ
  thứ tự ưu tiên, độ trễ và biến động sổ lệnh.
- Chưa bao gồm đầy đủ phí giao dịch và thuế.
- Không sử dụng điểm thanh khoản như một
  dự báo chắc chắn về biến động giá.

#### Technical

- SQLite có giới hạn khi mở rộng quy mô dữ liệu.
- Chưa thực hiện kiểm thử tải lớn.
- Chưa đo lường độ bao phủ mã nguồn.
- Chưa kiểm thử tự động toàn bộ giao diện.
- Chưa kiểm thử đầy đủ khả năng vận hành liên tục.
- Chưa triển khai cơ chế backoff tự động cho HTTP 429.
- Một số module Ranking, Anomaly Detection
  và Alerts thuộc kiến trúc cũ chưa được
  khôi phục khả năng kiểm thử đầy đủ.
- Một số script thử nghiệm cũ chưa được xác nhận
  tương thích với kiến trúc hiện hành.
- Bộ kiểm thử Mock không thay thế kiểm thử
  kết nối API thật.

### Release Status

- Loại phiên bản: Academic Release.
- Mô hình vận hành: Liquidity Score V2.
- Nguồn dữ liệu vận hành: SSI FastConnect API.
- Bộ kiểm thử hiện hành: 136/136 PASSED.
- Mục đích: Nghiên cứu và hỗ trợ phân tích.
- Trạng thái thương mại: Chưa triển khai.

---

## Development History

Phần này mô tả các giai đoạn phát triển dự án.

Các giai đoạn không được xem là những phiên bản
phát hành độc lập đã được gắn Git tag.

### Phase 1 - Project Foundation

- Xác định vấn đề nghiên cứu.
- Xác định đối tượng người dùng.
- Thiết kế kiến trúc ứng dụng.
- Xây dựng cấu trúc thư mục.
- Thiết lập môi trường Python.
- Xây dựng danh sách cổ phiếu VN30.
- Thiết kế cơ sở dữ liệu SQLite.
- Xây dựng cấu hình và biến môi trường.

### Phase 2 - Market Data Integration

- Nghiên cứu VPBankS NEO API.
- Thử nghiệm cơ chế xác thực.
- Chuyển sang nguồn dữ liệu SSI FastConnect.
- Xây dựng REST Client.
- Xây dựng WebSocket Client.
- Chuẩn hóa dữ liệu sổ lệnh.
- Xây dựng pipeline thu thập và lưu trữ.
- Thu thập dữ liệu thị trường thực tế.

### Phase 3 - Financial Analytics

- Xây dựng công thức Spread.
- Xây dựng công thức OBI.
- Xây dựng công thức Depth.
- Xây dựng công thức Foreign Flow.
- Xây dựng mô hình Slippage.
- Phát triển Liquidity Score V1.
- Phát triển Liquidity Score V2.
- Đánh giá các cấu hình trọng số.

### Phase 4 - Dashboard Development

- Xây dựng dashboard Streamlit.
- Phát triển biểu đồ Plotly.
- Xây dựng bản đồ nhiệt.
- Xây dựng bảng xếp hạng.
- Phát triển phân tích cổ phiếu.
- Phát triển phân tích lịch sử.
- Bổ sung mô phỏng thực hiện lệnh.
- Nâng cấp giao diện Financial Terminal.
- Chuẩn hóa nội dung theo góc nhìn nhà đầu tư.

### Phase 5 - Validation and Quality Assurance

- Kiểm tra chất lượng dữ liệu.
- Đánh giá mức độ đầy đủ theo phiên.
- Kiểm chứng mô hình trên dữ liệu lịch sử.
- Phân tích độ nhạy của trọng số.
- Sửa lỗi Slippage DataFrame.
- Cập nhật bộ kiểm thử SSI Pipeline.
- Cập nhật bộ kiểm thử Authentication.
- Cập nhật bộ kiểm thử REST Client.
- Cập nhật bộ kiểm thử Liquidity Score V2.
- Hoàn thành bộ kiểm thử hiện hành gồm
  136 trường hợp thành công.

### Phase 6 - Documentation and Deployment

- Chuẩn hóa danh sách thư viện.
- Thiết lập môi trường Python riêng biệt.
- Bổ sung requirements-lock.txt.
- Xây dựng script cài đặt và khởi động.
- Hoàn thiện Data Dictionary.
- Hoàn thiện Test Report.
- Xây dựng Changelog.
- Chuẩn bị tài liệu nghiệm thu đồ án.

---

## [Unreleased] - Planned Improvements

Các chức năng dưới đây là định hướng phát triển,
chưa được xem là chức năng đã hoàn thành.

### Data Infrastructure

- Mở rộng số phiên dữ liệu lịch sử.
- Tích hợp thêm dữ liệu giao dịch khớp lệnh.
- Xác minh đơn vị giá và khối lượng.
- Nâng cấp quản lý danh mục VN30 theo thời gian.
- Nghiên cứu PostgreSQL hoặc TimescaleDB.
- Cải thiện khả năng lưu trữ dữ liệu lớn.

### Financial Analytics

- Hiệu chỉnh mô hình theo từng cổ phiếu.
- Nghiên cứu hiệu chỉnh theo khung giờ giao dịch.
- Mở rộng kiểm định ngoài mẫu.
- Phân tích thanh khoản theo chế độ thị trường.
- Nghiên cứu ngưỡng cảnh báo thích ứng.
- Mở rộng mô phỏng chi phí thực hiện lệnh.
- Đánh giá độ ổn định của điểm thanh khoản
  trong các điều kiện thị trường khác nhau.

### Application

- Cải thiện hiệu năng truy vấn dữ liệu.
- Tối ưu tốc độ tải dashboard.
- Hoàn thiện hệ thống cảnh báo thanh khoản.
- Cải thiện khả năng sử dụng trên thiết bị di động.
- Nghiên cứu triển khai trên máy chủ từ xa.

### Quality Assurance

- Bổ sung kiểm thử WebSocket.
- Bổ sung kiểm thử kết nối lại.
- Đo lường Code Coverage.
- Kiểm thử hiệu năng.
- Kiểm thử giao diện tự động.
- Khôi phục hoặc loại bỏ có kiểm soát
  các module Analytics không còn sử dụng.
- Tích hợp Continuous Integration.
- Bổ sung kiểm thử bảo mật.

---

## Versioning Convention

Dự án tham khảo quy ước Semantic Versioning:

    MAJOR.MINOR.PATCH

- MAJOR: Thay đổi lớn về kiến trúc hoặc
  khả năng tương thích.
- MINOR: Bổ sung chức năng mới.
- PATCH: Sửa lỗi và cải thiện nhỏ.

Ví dụ:

- 1.0.0: Phiên bản nghiệm thu đồ án.
- 1.0.1: Phiên bản sửa lỗi.
- 1.1.0: Phiên bản bổ sung chức năng.
- 2.0.0: Phiên bản thay đổi kiến trúc lớn.

Các phiên bản tương lai chỉ mang tính minh họa,
không phải phiên bản đã được phát hành.

---

## References

- README.md
- DATA_DICTIONARY.md
- TEST_REPORT.md
- requirements-lock.txt
- Semantic Versioning: https://semver.org/
- Keep a Changelog: https://keepachangelog.com/

---

**Project:** VN30 Liquidity Radar

**Version:** 1.0.0 - Academic Release

**Last updated:** 01/12/2026

**Test status:** 136/136 PASSED
