
# TEST REPORT
# VN30 LIQUIDITY RADAR

## 1. Thông tin chung

| Hạng mục | Nội dung |
|---|---|
| Tên dự án | VN30 Liquidity Radar |
| Loại sản phẩm | Financial Technology Dashboard |
| Nguồn dữ liệu | SSI FastConnect API |
| Ngày kiểm thử | 01/12/2026 |
| Ngôn ngữ lập trình | Python 3.12.4 |
| Hệ điều hành | Windows |
| Framework kiểm thử | pytest 9.2.0 |
| Môi trường | Virtual Environment (.venv) |
| Phạm vi | Unit Testing và Integration Testing |
| Kết quả | 136/136 PASSED |
| Thời gian thực thi | 1.47 giây |

## 2. Mục tiêu kiểm thử

Hoạt động kiểm thử được thực hiện nhằm:

- Xác minh tính chính xác của các công thức tài chính.
- Kiểm tra tính nhất quán của Liquidity Score V2.
- Đánh giá khả năng xử lý dữ liệu thiếu và bất hợp lệ.
- Kiểm tra quá trình chuẩn hóa và lưu trữ dữ liệu.
- Kiểm tra cơ chế xác thực SSI FastConnect API.
- Xác minh khả năng xử lý lỗi HTTP và lỗi kết nối.
- Kiểm tra tính tái lập của các kết quả tính toán.
- Hạn chế rủi ro phát sinh khi nâng cấp mã nguồn.

## 3. Phương pháp kiểm thử

### 3.1. Unit Testing

Kiểm thử độc lập các hàm và thành phần nghiệp vụ,
bao gồm:

- Bid-Ask Spread.
- Order Book Imbalance (OBI).
- Order Book Depth.
- Foreign Flow.
- Slippage.
- Liquidity Score V2.
- Authentication.
- REST API Client.

### 3.2. Integration Testing

Kiểm tra sự phối hợp giữa các thành phần:

- Chuẩn hóa dữ liệu đầu vào.
- Tính toán các chỉ tiêu tài chính.
- Tổng hợp điểm thanh khoản.
- Lưu trữ và truy xuất SQLite.
- Xử lý dữ liệu trùng lặp.
- Kiểm tra tính nhất quán giữa các chỉ tiêu.

### 3.3. Mock Testing

Các trường hợp kiểm thử Authentication và REST API
Client sử dụng đối tượng Mock để mô phỏng:

- Phản hồi API thành công.
- Token hết hạn.
- Lỗi xác thực.
- Lỗi kết nối.
- HTTP 401, 403, 404, 429 và 500.
- Phản hồi JSON không hợp lệ.
- Phản hồi không có dữ liệu.

Phương pháp này cho phép kiểm thử logic ứng dụng
mà không cần gửi yêu cầu thực tế đến máy chủ SSI.

### 3.4. Boundary and Negative Testing

Kiểm thử các trường hợp biên và dữ liệu bất hợp lệ:

- Giá bằng 0 hoặc âm.
- Khối lượng âm.
- Giá trị NaN và Infinity.
- Dữ liệu bị thiếu.
- Sổ lệnh không hợp lệ.
- Tỷ lệ khớp ngoài khoảng [0, 1].
- Trọng số mô hình không hợp lệ.
- Giá trị đầu vào cực đoan.

## 4. Môi trường kiểm thử

Các kiểm thử được thực hiện trong môi trường
Python Virtual Environment riêng biệt.

Thông tin môi trường:

- Platform: win32
- Python: 3.12.4
- pytest: 9.2.0
- pluggy: 1.7.0
- anyio: 4.16.0

Danh sách thư viện và phiên bản được quản lý
thông qua:

- requirements.txt
- requirements-lock.txt

Việc sử dụng môi trường riêng giúp hạn chế xung đột
thư viện và hỗ trợ tái lập kết quả trên máy khác.

## 5. Tổng hợp kết quả

| Module | Test cases | Passed | Failed | Pass rate |
|---|---:|---:|---:|---:|
| Finance Engine | 52 | 52 | 0 | 100% |
| Liquidity Score V2 | 39 | 39 | 0 | 100% |
| SSI REST Client | 20 | 20 | 0 | 100% |
| SSI Authentication | 15 | 15 | 0 | 100% |
| SSI Pipeline | 9 | 9 | 0 | 100% |
| Data Collector | 1 | 1 | 0 | 100% |
| **TOTAL** | **136** | **136** | **0** | **100%** |

Kết quả thực thi:

    collected 136 items
    136 passed in 1.47s

Không ghi nhận trường hợp thất bại hoặc lỗi
thu thập test trong lần chạy bộ kiểm thử hiện hành.

## 6. Kết quả kiểm thử chi tiết

### 6.1. Finance Engine

File: tests/test_finance.py

| Nhóm kiểm thử | Số test | Kết quả |
|---|---:|---|
| Bid-Ask Spread | 12 | PASS |
| Order Book Imbalance | 13 | PASS |
| Order Book Depth | 6 | PASS |
| Foreign Flow | 11 | PASS |
| Slippage | 7 | PASS |
| Cross-module Consistency | 3 | PASS |
| Tổng cộng | 52 | PASS |

Các kiểm thử xác nhận:

- Chênh lệch giá mua và bán được tính đúng.
- OBI phản ánh sự mất cân bằng sổ lệnh.
- Độ sâu được tính từ các mức giá và khối lượng.
- Công thức dòng vốn ngoại xử lý đúng dữ liệu đầu vào.
- Mô phỏng trượt giá hỗ trợ cả chiều mua và bán.
- Trường hợp khớp một phần được xử lý phù hợp.
- Các chỉ tiêu tài chính có tính nhất quán.

Lưu ý: kiểm thử Foreign Flow xác minh công thức
tính toán, không xác nhận dữ liệu dòng vốn ngoại
đang được cung cấp đầy đủ bởi luồng SSI Quote.

### 6.2. Liquidity Score V2

File: tests/test_analytics.py

Tổng số trường hợp: 39.

Kết quả: 39/39 PASSED.

Các kiểm thử tập trung vào ba thành phần:

- Spread Score.
- Depth Score.
- Execution Score.

Công thức tổng hợp:

    LS = 0.45*S + 0.45*D + 0.10*E

Trong đó:

- S: Điểm chênh lệch giá mua - bán.
- D: Điểm độ sâu sổ lệnh.
- E: Điểm khả năng thực hiện lệnh.

| Nội dung | Kỳ vọng | Kết quả |
|---|---|---|
| Spread giảm | Điểm tăng | PASS |
| Depth tăng | Điểm tăng | PASS |
| Slippage tăng | Điểm giảm | PASS |
| Fill ratio tăng | Điểm tăng | PASS |
| P10/P90 Spread | Điểm chuẩn 90/10 | PASS |
| P10/P90 Depth | Điểm chuẩn 10/90 | PASS |
| Trọng số mặc định | 45%-45%-10% | PASS |
| Trọng số thay thế | Tính đúng theo cấu hình | PASS |
| Thiếu thành phần | Không tạo điểm tổng hợp mặc định | PASS |
| Dữ liệu bất hợp lệ | Không tạo điểm sai | PASS |
| Giá trị cực đoan | Điểm trong khoảng 0-100 | PASS |
| Thay đổi OBI | Không trực tiếp thay đổi điểm | PASS |
| Tính tái lập | Cùng đầu vào, cùng kết quả | PASS |

Kết quả cho thấy mô hình đáp ứng các đặc tính
đơn điệu và công thức tài chính đã thiết kế
trong phạm vi các trường hợp kiểm thử.

### 6.3. SSI REST Client

File: tests/test_client.py

| Nhóm kiểm thử | Số test | Kết quả |
|---|---:|---|
| Endpoint và tham số | 5 | PASS |
| Header và bảo mật kết nối | 2 | PASS |
| Endpoint không hợp lệ | 3 | PASS |
| Timeframe không hợp lệ | 1 | PASS |
| Làm mới token | 2 | PASS |
| HTTP Error | 4 | PASS |
| Network Timeout | 1 | PASS |
| Invalid JSON | 1 | PASS |
| Empty Market Data | 1 | PASS |
| Tổng cộng | 20 | PASS |

Các kiểm thử xác nhận REST Client:

- Chỉ sử dụng các endpoint dữ liệu được cho phép.
- Gửi yêu cầu đến máy chủ SSI đã cấu hình.
- Không tự động chuyển hướng HTTP.
- Không gửi yêu cầu đặt lệnh trong các test.
- Làm mới token khi nhận HTTP 401 lần đầu.
- Dừng thử lại khi tiếp tục nhận HTTP 401.
- Phát hiện lỗi HTTP và lỗi kết nối.
- Xử lý phản hồi JSON không hợp lệ.

### 6.4. SSI Authentication

File: tests/test_auth.py

Tổng số trường hợp: 15.

Kết quả: 15/15 PASSED.

Các chức năng được kiểm thử:

- Đăng nhập và lưu token tạm thời.
- Cấu hình yêu cầu xác thực.
- Tự động làm mới token gần hết hạn.
- Làm mới token theo yêu cầu.
- Hủy token đã lưu.
- Tạo Authorization Header.
- Phát hiện thiếu API Key.
- Phát hiện thiếu API Secret.
- Xử lý lỗi HTTP 401 và 500.
- Xử lý lỗi timeout.
- Xử lý JSON không hợp lệ.
- Phát hiện thiếu access token.
- Phát hiện token hết hạn.
- Xử lý thời gian hết hạn theo giây.

Các test sử dụng thông tin xác thực giả lập.

Thông báo lỗi được kiểm tra để hạn chế việc
tiết lộ thông tin xác thực trong các tình huống
đã mô phỏng.

### 6.5. SSI Pipeline

File: tests/test_ssi_pipeline.py

| Test case | Kết quả |
|---|---|
| Valid Book and Metrics | PASS |
| Liquidity Score Formula | PASS |
| Score Disabled | PASS |
| Missing Book | PASS |
| Crossed Book | PASS |
| Negative Volume | PASS |
| Zero Depth | PASS |
| Price Multiplier | PASS |
| SQLite Round Trip | PASS |

Tổng cộng: 9/9 PASSED.

Kết quả xác nhận pipeline có khả năng:

- Tiếp nhận dữ liệu sổ lệnh hợp lệ.
- Từ chối các trường hợp dữ liệu lỗi đã kiểm thử.
- Tính toán các chỉ tiêu tài chính.
- Bật hoặc tắt Liquidity Score V2.
- Áp dụng hệ số điều chỉnh giá.
- Lưu trữ và truy xuất dữ liệu SQLite.

Kiểm thử lưu trữ sử dụng cơ sở dữ liệu tạm thời.

### 6.6. Data Collector

File: tests/test_collector.py

Tổng số trường hợp: 1.

Kết quả: 1/1 PASSED.

Kiểm thử xác minh quá trình tiếp nhận dữ liệu
và xử lý bản ghi trùng lặp trong cơ sở dữ liệu.

## 7. Các vấn đề phát hiện và biện pháp xử lý

### 7.1. Lỗi đặt tên cột Slippage

Hiện tượng:

Tên cột đầu ra của DataFrame bị lặp tiền tố,
ví dụ slippage_slippage_bps.

Ảnh hưởng:

Các thành phần phân tích không truy xuất được
tên cột chuẩn slippage_bps.

Biện pháp:

Chuẩn hóa tên cột và duy trì alias tương thích
với mã nguồn cũ.

Kết quả:

52/52 Finance Engine tests PASSED.

### 7.2. Bộ kiểm thử Pipeline không còn phù hợp

Hiện tượng:

Test cũ kỳ vọng Liquidity Score chưa được kích hoạt,
trong khi pipeline hiện hành sử dụng Score V2.

Biện pháp:

Cập nhật kỳ vọng theo chức năng hiện hành,
đồng thời kiểm tra cả chế độ bật và tắt điểm số.

Kết quả:

9/9 SSI Pipeline tests PASSED.

### 7.3. Bộ kiểm thử Authentication và REST Client cũ

Hiện tượng:

Các test tham chiếu module NEO API không còn
tồn tại trong cấu trúc mã nguồn hiện hành.

Biện pháp:

Xây dựng bộ kiểm thử tương ứng với SSI
Authentication và SSI REST Client.

Kết quả:

- Authentication: 15/15 PASSED.
- REST Client: 20/20 PASSED.

### 7.4. Bộ kiểm thử Analytics cũ

Hiện tượng:

Test tham chiếu module cấu hình và tính điểm
không còn tồn tại.

Biện pháp:

Xây dựng bộ kiểm thử chuyên biệt cho
Liquidity Score V2 đang vận hành.

Bộ test cũ được sao lưu để phục vụ đối chiếu.

Kết quả:

39/39 Liquidity Score V2 tests PASSED.

Các chức năng Ranking, Anomaly Detection và
Alerts thuộc kiến trúc cũ chưa được khôi phục
kiểm thử trong đợt này.

## 8. So sánh trước và sau nâng cấp

| Giai đoạn | Passed | Failed |
|---|---:|---:|
| Kiểm thử giới hạn ban đầu | 54 | 2 |
| Sau cập nhật SSI Pipeline | 62 | 0 |
| Sau cập nhật Authentication | 77 | 0 |
| Sau cập nhật REST Client | 97 | 0 |
| Bộ kiểm thử hiện hành | 136 | 0 |

Số trường hợp kiểm thử thành công tăng từ
54 lên 136, tương đương tăng 151.85%.

Tỷ lệ thành công trong các test đã thực thi
tăng từ 96.43% lên 100%.

Các lần chạy có phạm vi khác nhau do bộ kiểm thử
được mở rộng và thay thế các test không còn
phù hợp với kiến trúc hiện hành.

Vì vậy, mức tăng số lượng test không đồng nghĩa
với mức tăng tương ứng về độ bao phủ mã nguồn.

## 9. Kiểm chứng mô hình bằng dữ liệu thị trường

Unit Testing và kiểm chứng thực nghiệm là
hai hoạt động đánh giá khác nhau.

Unit Testing xác minh công thức và logic
triển khai trong các trường hợp xác định.

Kiểm chứng thực nghiệm đánh giá mối liên hệ
giữa điểm thanh khoản và khả năng thực hiện
lệnh mô phỏng trên dữ liệu thị trường.

Dự án sử dụng:

- Phân chia dữ liệu theo thời gian.
- Hiệu chỉnh tham số trên các phiên lịch sử.
- Đánh giá trên phiên 30/11/2026.
- Tương quan thứ hạng Spearman.
- Phân tích tỷ lệ khớp lệnh.
- Phân tích chi phí trượt giá.
- Phân tích độ nhạy trọng số.

Kết quả thực nghiệm được trình bày riêng
trong phần Model Validation của dự án.

Phiên đánh giá đã được xem xét trong quá trình
nghiên cứu, do đó chưa được xem là tập kiểm định
độc lập hoàn toàn.

## 10. Hướng dẫn tái lập kiểm thử

### Bước 1: Tạo môi trường Python

    python -m venv .venv

### Bước 2: Cài đặt thư viện

    .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

### Bước 3: Kiểm tra xung đột thư viện

    .\.venv\Scripts\python.exe -m pip check

### Bước 4: Chạy bộ kiểm thử

    .\.venv\Scripts\python.exe -m pytest tests -v

Kết quả tham chiếu:

    136 passed in 1.47s

Thời gian thực thi có thể thay đổi tùy thuộc
vào cấu hình máy tính.

### Bước 5: Xuất báo cáo kiểm thử

Xuất kết quả dạng văn bản bằng PowerShell:

    .\.venv\Scripts\python.exe -m pytest tests -v | Tee-Object -FilePath test_results.txt

Xuất kết quả dạng JUnit XML:

    .\.venv\Scripts\python.exe -m pytest tests --junitxml=test_results.xml

## 11. Tiêu chí nghiệm thu

| Tiêu chí | Kết quả |
|---|---|
| Bộ kiểm thử hiện hành chạy thành công | Đạt |
| Không có test thất bại | Đạt |
| Không có lỗi import trong bộ test hiện hành | Đạt |
| Công thức tài chính đã kiểm thử | Đạt |
| Xử lý dữ liệu lỗi đã kiểm thử | Đạt |
| Lưu trữ SQLite đã kiểm thử | Đạt |
| Xác thực API bằng Mock | Đạt |
| REST Client bằng Mock | Đạt |
| Kiểm thử tải lớn | Chưa thực hiện |
| Kiểm thử giao diện tự động | Chưa thực hiện |
| Độ bao phủ mã nguồn | Chưa đo lường |
| Kiểm thử đầy đủ module Analytics cũ | Chưa hoàn thành |

## 12. Giới hạn của hoạt động kiểm thử

- Tỷ lệ PASS 100% không đồng nghĩa với độ bao phủ
  mã nguồn 100%.

- Các test Authentication và REST Client sử dụng
  Mock, không thay thế kiểm thử kết nối API thật.

- Chưa thực hiện kiểm thử tải lớn và khả năng
  vận hành liên tục trong thời gian dài.

- Chưa thực hiện kiểm thử giao diện tự động
  trên nhiều trình duyệt và thiết bị.

- Các module Ranking, Anomaly Detection và Alerts
  thuộc kiến trúc cũ chưa được kiểm thử đầy đủ.

- REST Client hiện phát hiện HTTP 429 nhưng chưa
  triển khai cơ chế tự động chờ và thử lại.

- Các kiểm thử chưa xác nhận đầy đủ đơn vị giá
  và khối lượng từ nhà cung cấp dữ liệu.

- Mô hình thanh khoản sử dụng ba mức giá mua
  và ba mức giá bán, không đại diện toàn bộ
  độ sâu thị trường.

- Kiểm thử công thức không chứng minh khả năng
  dự báo lợi nhuận hoặc biến động giá cổ phiếu.

- Điểm thanh khoản là chỉ tiêu hỗ trợ phân tích,
  không phải khuyến nghị đầu tư.

## 13. Hướng phát triển kiểm thử

- Đo lường Code Coverage bằng pytest-cov.
- Bổ sung kiểm thử WebSocket và tự động kết nối lại.
- Bổ sung kiểm thử hiệu năng với dữ liệu lớn.
- Kiểm thử giao diện Streamlit tự động.
- Kiểm thử độ trễ từ thu thập đến hiển thị.
- Bổ sung kiểm thử Ranking và Alerts nếu tiếp tục
  sử dụng các module này.
- Mở rộng dữ liệu kiểm chứng thực nghiệm.
- Tích hợp kiểm thử tự động vào CI/CD.

## 14. Kết luận

VN30 Liquidity Radar đã hoàn thành bộ kiểm thử
hiện hành gồm 136 trường hợp thuộc sáu nhóm
chức năng.

Toàn bộ 136 trường hợp đều thành công, với
thời gian thực thi ghi nhận là 1.47 giây.

Kết quả cung cấp bằng chứng về tính đúng đắn
của các công thức tài chính, khả năng xử lý
các tình huống dữ liệu đã kiểm thử, cơ chế
lưu trữ SQLite và logic giao tiếp REST API.

Tuy nhiên, kết quả không loại trừ khả năng
tồn tại lỗi ngoài phạm vi kiểm thử.

Dự án đáp ứng tiêu chí nghiệm thu của bộ
kiểm thử hiện hành và có cơ sở để tiếp tục
hoàn thiện thành một sản phẩm FinTech
hỗ trợ phân tích thanh khoản thị trường.

---

**Project:** VN30 Liquidity Radar

**Test status:** 136/136 PASSED

**Pass rate:** 100%

**Test date:** 01/12/2026

**Document:** TEST_REPORT.md
