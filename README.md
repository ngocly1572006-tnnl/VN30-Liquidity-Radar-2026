
# VN30 LIQUIDITY RADAR

### Hệ thống phân tích và giám sát thanh khoản cổ phiếu VN30

![Version](https://img.shields.io/badge/Version-1.0.0-blue)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red)
![Database](https://img.shields.io/badge/Database-SQLite-lightblue)
![Data](https://img.shields.io/badge/Data-SSI_FastConnect-orange)
![Tests](https://img.shields.io/badge/Tests-136%2F136_Passed-brightgreen)
![Status](https://img.shields.io/badge/Status-Academic_Release-blue)

---

## 1. Tổng quan dự án

VN30 Liquidity Radar là hệ thống FinTech hỗ trợ
theo dõi, phân tích và đánh giá thanh khoản
của các cổ phiếu thuộc rổ chỉ số VN30.

Hệ thống sử dụng dữ liệu sổ lệnh từ SSI
FastConnect API, kết hợp các phương pháp
phân tích cấu trúc vi mô thị trường để đánh giá
điều kiện thực hiện giao dịch.

Thay vì chỉ quan sát giá và khối lượng giao dịch,
hệ thống tập trung vào:

- Chênh lệch giá mua và bán.
- Độ sâu sổ lệnh.
- Mất cân bằng cung cầu.
- Chi phí trượt giá mô phỏng.
- Khả năng thực hiện lệnh.
- Điểm thanh khoản tổng hợp.
- Biến động thanh khoản theo thời gian.

Kết quả được trực quan hóa thông qua dashboard
Streamlit theo phong cách Financial Terminal.

Dự án được phát triển phục vụ mục đích học tập,
nghiên cứu và hỗ trợ phân tích tài chính.

## 2. Vấn đề tài chính

Thanh khoản là một trong những yếu tố quan trọng
ảnh hưởng đến khả năng thực hiện giao dịch
và chi phí giao dịch của nhà đầu tư.

Một cổ phiếu có khối lượng giao dịch lớn
không nhất thiết luôn có điều kiện thanh khoản
tốt tại mọi thời điểm.

Nhà đầu tư có thể gặp các vấn đề:

- Chênh lệch giá mua và bán mở rộng.
- Khối lượng chờ mua hoặc bán suy giảm.
- Mất cân bằng cung cầu trong sổ lệnh.
- Không thể thực hiện toàn bộ khối lượng mong muốn.
- Chi phí thực hiện lệnh cao hơn dự kiến.
- Thanh khoản thay đổi nhanh trong phiên.

VN30 Liquidity Radar được xây dựng nhằm cung cấp
một góc nhìn tổng hợp về các vấn đề trên,
hỗ trợ nhà đầu tư đánh giá điều kiện thanh khoản
trước khi đưa ra quyết định giao dịch.

## 3. Mục tiêu dự án

### 3.1. Mục tiêu tài chính

- Đo lường chất lượng thanh khoản cổ phiếu.
- So sánh thanh khoản giữa các cổ phiếu VN30.
- Theo dõi diễn biến thanh khoản trong phiên.
- Phân tích sự mất cân bằng sổ lệnh.
- Mô phỏng chi phí thực hiện giao dịch.
- Đánh giá thanh khoản hiện tại so với lịch sử.
- Xây dựng mô hình điểm thanh khoản tổng hợp.
- Kiểm chứng các đặc tính của mô hình.

### 3.2. Mục tiêu công nghệ

- Tích hợp nguồn dữ liệu thị trường thực tế.
- Xây dựng pipeline thu thập dữ liệu.
- Chuẩn hóa và kiểm tra dữ liệu đầu vào.
- Lưu trữ dữ liệu có cấu trúc.
- Tự động tính toán các chỉ tiêu tài chính.
- Xây dựng dashboard tương tác.
- Đảm bảo khả năng tái lập môi trường.
- Kiểm thử các chức năng nghiệp vụ và kỹ thuật.

## 4. Đối tượng người dùng

| Đối tượng | Nhu cầu |
|---|---|
| Nhà đầu tư cá nhân | Đánh giá điều kiện thanh khoản trước giao dịch |
| Nhà giao dịch ngắn hạn | Theo dõi sổ lệnh và chi phí thực hiện lệnh |
| Chuyên viên phân tích | So sánh thanh khoản giữa các cổ phiếu |
| Chuyên viên môi giới | Hỗ trợ phân tích điều kiện giao dịch |
| Sinh viên tài chính | Nghiên cứu cấu trúc vi mô thị trường |
| Nhà nghiên cứu | Kiểm chứng các chỉ tiêu thanh khoản |

## 5. Chức năng chính

### 5.1. Tổng quan thị trường

- Điểm thanh khoản tổng hợp của nhóm VN30.
- Chênh lệch giá mua và bán.
- Mất cân bằng sổ lệnh.
- Số lượng cổ phiếu có dữ liệu hợp lệ.
- Bản đồ nhiệt thanh khoản.
- Bảng xếp hạng cổ phiếu.
- Phân bố trạng thái thanh khoản.
- Diễn biến thanh khoản trong phiên.
- Thông tin thời điểm cập nhật dữ liệu.

### 5.2. Phân tích cổ phiếu

- Lựa chọn cổ phiếu VN30.
- Theo dõi các chỉ tiêu thanh khoản.
- Quan sát ba mức giá mua và bán.
- Phân tích khối lượng chờ mua và bán.
- Phân tích OBI.
- Theo dõi lịch sử điểm thanh khoản.
- Mô phỏng thực hiện lệnh mua hoặc bán.
- Ước tính tỷ lệ khớp và chi phí thực hiện lệnh.

### 5.3. Xu hướng thanh khoản

- Tổng hợp dữ liệu theo khung 5 phút.
- So sánh với các phiên giao dịch trước.
- So sánh các chỉ tiêu tại cùng khung giờ.
- Phân tích biến động thanh khoản.
- Theo dõi độ đầy đủ của dữ liệu.
- Không nội suy dữ liệu thị trường bị thiếu.

### 5.4. Hiểu điểm thanh khoản

- Giải thích ý nghĩa điểm thanh khoản.
- Minh họa thang điểm từ 0 đến 100.
- Giải thích các thành phần của mô hình.
- Hướng dẫn cách đọc điểm thanh khoản.
- Hỗ trợ nhà đầu tư hiểu điều kiện thực hiện lệnh.

### 5.5. Phương pháp và dữ liệu

- Trình bày nguồn dữ liệu.
- Giải thích công thức tài chính.
- Trình bày phương pháp chuẩn hóa.
- Giải thích trọng số mô hình.
- Trình bày kết quả kiểm chứng thực nghiệm.
- Công bố các giả định và giới hạn nghiên cứu.

## 6. Kiến trúc hệ thống

```mermaid
flowchart TD
    A[SSI FastConnect API] --> B[REST API Client]
    A --> C[WebSocket Client]
    C --> D[Raw JSONL Storage]
    C --> E[SSI Data Pipeline]
    D --> E
    E --> F[Data Normalization]
    F --> G[Data Validation]
    G --> H[Financial Analytics]
    H --> I[Liquidity Score V2]
    G --> J[SQLite Database]
    I --> J
    J --> K[Data Repository]
    K --> L[Streamlit Dashboard]
    K --> M[Model Validation]
    M --> N[Validation CSV Results]
    N --> L
```

Hệ thống được tổ chức thành các lớp:

| Lớp | Chức năng |
|---|---|
| Data Source | Cung cấp dữ liệu thị trường |
| API Integration | Xác thực và kết nối SSI |
| Data Pipeline | Tiếp nhận và chuẩn hóa dữ liệu |
| Data Validation | Kiểm tra tính hợp lệ |
| Financial Engine | Tính toán chỉ tiêu tài chính |
| Storage | Lưu trữ dữ liệu |
| Repository | Truy xuất dữ liệu |
| Analytics | Phân tích và kiểm chứng mô hình |
| Presentation | Trực quan hóa trên dashboard |

## 7. Công nghệ sử dụng

| Công nghệ | Mục đích |
|---|---|
| Python 3.12 | Ngôn ngữ lập trình |
| Streamlit | Xây dựng dashboard |
| Plotly | Trực quan hóa dữ liệu |
| Pandas | Xử lý dữ liệu |
| NumPy | Tính toán định lượng |
| SciPy | Phân tích thống kê |
| SQLite | Lưu trữ dữ liệu |
| Requests | Kết nối REST API |
| WebSocket Client | Thu thập dữ liệu trực tuyến |
| Python Dotenv | Quản lý biến môi trường |
| PyYAML | Hỗ trợ quản lý cấu hình |
| pytest | Kiểm thử phần mềm |
| Virtual Environment | Cô lập môi trường thư viện |
| SSI FastConnect API | Nguồn dữ liệu thị trường |

## 8. Cấu trúc thư mục

Cấu trúc các thành phần chính:

```text
VN30-Liquidity-Radar-main/
│
├── app.py
├── README.md
├── CHANGELOG.md
├── DATA_DICTIONARY.md
├── TEST_REPORT.md
│
├── requirements.txt
├── requirements-lock.txt
├── setup.bat
├── run_dashboard.bat
├── .env.example
├── .gitignore
│
├── .streamlit/
│   └── config.toml
│
├── config/
│   ├── settings.py
│   └── vn30_symbols.py
│
├── src/
│   ├── ssi_api/
│   │   ├── auth.py
│   │   ├── client.py
│   │   ├── endpoints.py
│   │   ├── normalizer.py
│   │   └── websocket.py
│   │
│   ├── data/
│   │   ├── collector.py
│   │   ├── database.py
│   │   └── repository.py
│   │
│   ├── finance/
│   │   ├── spread.py
│   │   ├── obi.py
│   │   ├── depth.py
│   │   ├── foreign_flow.py
│   │   ├── slippage.py
│   │   ├── liquidity_score.py
│   │   └── liquidity_score_v2.py
│   │
│   ├── analytics/
│   │   ├── ranking.py
│   │   ├── anomaly.py
│   │   └── alerts.py
│   │
│   └── dashboard/
│       ├── charts.py
│       ├── components.py
│       ├── overview.py
│       └── stock_detail.py
│
├── scripts/
│   ├── init_database.py
│   ├── build_baseline.py
│   └── generate_demo_data.py
│
├── tests/
│   ├── test_finance.py
│   ├── test_collector.py
│   ├── test_ssi_pipeline.py
│   ├── test_auth.py
│   ├── test_client.py
│   └── test_analytics.py
│
├── ssi_pipeline.py
├── run_ssi_pipeline.py
├── run_ssi_stream.py
├── import_ssi_jsonl.py
├── model_validation.py
│
├── data/
└── validation_results/
```

Cấu trúc trên tập trung vào các thành phần chính,
không liệt kê toàn bộ script chẩn đoán, file cache,
file sao lưu hoặc dữ liệu phát sinh khi vận hành.

Một số module analytics, dashboard và script
thuộc kiến trúc cũ được giữ lại để tham khảo,
không đồng nghĩa với việc tất cả đang được sử dụng
trong ứng dụng hiện hành.

## 9. Hướng dẫn cài đặt nhanh

### 9.1. Yêu cầu hệ thống

- Windows 10 hoặc Windows 11.
- Python 3.12.
- Kết nối Internet nếu thu thập dữ liệu trực tuyến.
- Tài khoản SSI FastConnect hợp lệ nếu sử dụng API.
- Dung lượng lưu trữ phù hợp với dữ liệu lịch sử.

### 9.2. Cài đặt tự động

Mở thư mục dự án.

Chạy file:

    setup.bat

Script hỗ trợ:

- Tạo Virtual Environment.
- Cài đặt thư viện.
- Ưu tiên requirements-lock.txt nếu tồn tại.
- Kiểm tra xung đột thư viện.

Sau khi cài đặt, chạy:

    run_dashboard.bat

Dashboard mặc định được mở tại:

    http://localhost:8501

### 9.3. Cài đặt thủ công

Mở PowerShell tại thư mục dự án.

Tạo môi trường Python:

    python -m venv .venv

Nâng cấp pip:

    .\.venv\Scripts\python.exe -m pip install --upgrade pip

Cài đặt phiên bản thư viện đã cố định:

    .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

Nếu không có requirements-lock.txt:

    .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Kiểm tra xung đột thư viện:

    .\.venv\Scripts\python.exe -m pip check

Khởi động dashboard:

    .\.venv\Scripts\python.exe -m streamlit run app.py

Nếu cổng 8501 đang được sử dụng:

    .\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502

## 10. Cấu hình SSI FastConnect API

### 10.1. Tạo file môi trường

Sao chép file .env.example thành .env:

    Copy-Item .env.example .env

Mở file .env và điền thông tin xác thực
do nhà cung cấp API cấp.

Ví dụ cấu trúc:

```dotenv
SSI_API_KEY=
SSI_API_SECRET=
SSI_STREAM_URL=wss://stream.ssi.com.vn/ws/v3
SSI_INCLUDE_TRADES=0
SSI_PRICE_MULTIPLIER=1
SSI_ENABLE_EXPERIMENTAL_SCORE=1
```

### 10.2. Giải thích biến môi trường

| Biến | Ý nghĩa |
|---|---|
| SSI_API_KEY | Khóa truy cập API |
| SSI_API_SECRET | Khóa bí mật |
| SSI_STREAM_URL | Địa chỉ WebSocket |
| SSI_INCLUDE_TRADES | Bật hoặc tắt đăng ký bản tin giao dịch |
| SSI_PRICE_MULTIPLIER | Hệ số điều chỉnh giá |
| SSI_ENABLE_EXPERIMENTAL_SCORE | Bật hoặc tắt Liquidity Score V2 |

Hệ số giá mặc định bằng 1.

Không tự ý thay đổi hệ số giá khi chưa xác minh
đơn vị dữ liệu của nhà cung cấp.

Việc đăng ký bản tin giao dịch không đồng nghĩa
với việc dữ liệu giao dịch đã được tích hợp
đầy đủ vào pipeline phân tích hiện hành.

Không đưa file .env chứa thông tin thật
lên GitHub hoặc vào file nộp bài.

## 11. Hướng dẫn vận hành

### 11.1. Khởi tạo cơ sở dữ liệu

    .\.venv\Scripts\python.exe scripts/init_database.py

### 11.2. Thu thập dữ liệu trực tuyến

Mở PowerShell tại thư mục dự án:

    .\.venv\Scripts\python.exe run_ssi_pipeline.py

Pipeline thực hiện:

1. Xác thực SSI FastConnect.
2. Kết nối WebSocket.
3. Đăng ký dữ liệu cổ phiếu VN30.
4. Tiếp nhận bản tin.
5. Chuẩn hóa dữ liệu.
6. Kiểm tra tính hợp lệ.
7. Tính toán chỉ tiêu tài chính.
8. Tính điểm thanh khoản.
9. Lưu trữ dữ liệu.

### 11.3. Khởi động dashboard

Mở một cửa sổ PowerShell khác:

    .\.venv\Scripts\python.exe -m streamlit run app.py

Pipeline và dashboard có thể chạy đồng thời.

### 11.4. Chế độ dữ liệu lịch sử

Nếu đã có cơ sở dữ liệu thị trường hợp lệ,
người dùng có thể khởi động dashboard mà
không cần kết nối SSI API trực tuyến.

Chế độ này phù hợp với:

- Trình diễn ngoài giờ giao dịch.
- Phân tích dữ liệu lịch sử.
- Nghiên cứu và kiểm chứng mô hình.
- Nghiệm thu đồ án.

Cần cung cấp cơ sở dữ liệu tương thích
để hiển thị dữ liệu lịch sử.

Chỉ khởi tạo SQLite rỗng sẽ không tạo ra
dữ liệu thị trường.

### 11.5. Dừng ứng dụng

Nhấn Ctrl+C tại cửa sổ PowerShell đang chạy
pipeline hoặc dashboard.

## 12. Nguồn dữ liệu

### 12.1. Nhà cung cấp

Nguồn dữ liệu vận hành:

SSI FastConnect API.

Tài liệu tham khảo:

https://developers.ssi.com.vn/

Dự án ban đầu nghiên cứu kiến trúc VPBankS NEO API,
sau đó chuyển sang sử dụng SSI FastConnect
làm nguồn dữ liệu vận hành.

NEO API không phải nguồn dữ liệu chính
của phiên bản hiện hành.

### 12.2. Phạm vi dữ liệu

- Cổ phiếu thuộc danh sách VN30 được cấu hình.
- Ba mức giá mua tốt nhất.
- Ba mức giá bán tốt nhất.
- Khối lượng tại từng mức giá.
- Mã cổ phiếu.
- Thời gian bản tin.
- Thông tin nguồn dữ liệu.

### 12.3. Dữ liệu REST

REST Client hỗ trợ các nhóm dữ liệu:

- Danh sách chứng khoán theo sàn hoặc chỉ số.
- Thông tin tổng hợp chứng khoán.
- Dữ liệu OHLC.
- Danh sách chỉ số.

Khả năng gọi endpoint trong mã nguồn
không đồng nghĩa với việc toàn bộ các endpoint
đã được kiểm chứng trực tiếp trên máy chủ
hoặc được sử dụng trong dashboard.

### 12.4. Dữ liệu WebSocket

Pipeline hiện hành tập trung vào bản tin Quote
của các cổ phiếu VN30.

Dữ liệu được lưu dưới dạng:

- Sự kiện JSONL.
- Snapshot chuẩn hóa.
- Chỉ tiêu tài chính.
- Điểm thanh khoản.

### 12.5. Chất lượng dữ liệu

Hệ thống kiểm tra các trường hợp:

- Thiếu trường dữ liệu bắt buộc.
- Giá không hợp lệ.
- Khối lượng âm.
- Sổ lệnh không đúng thứ tự giá.
- Giá mua vượt giá bán.
- Độ sâu bằng 0.
- Bản ghi trùng lặp.

Dữ liệu bị thiếu không được tự động tạo
hoặc nội suy thành dữ liệu thị trường thật.

## 13. Phương pháp phân tích tài chính

### 13.1. Giá trung tâm - Mid Price

    M = (A1 + B1) / 2

Trong đó:

- A1: Giá bán tốt nhất.
- B1: Giá mua tốt nhất.
- M: Giá trung tâm.

### 13.2. Chênh lệch giá mua và bán

Chênh lệch tuyệt đối:

    Spread = A1 - B1

Chênh lệch tương đối:

    Spread_bps = [(A1 - B1) / M] * 10000

Một basis point tương đương 0.01%.

Spread thấp thường phản ánh chi phí giao dịch
tức thời thấp hơn, nếu các yếu tố khác không đổi.

### 13.3. Mất cân bằng sổ lệnh - OBI

    OBI = (QB - QA) / (QB + QA)

Trong đó:

    QB = BQ1 + BQ2 + BQ3

    QA = AQ1 + AQ2 + AQ3

- QB: Tổng khối lượng chờ mua.
- QA: Tổng khối lượng chờ bán.

OBI nằm trong khoảng từ -1 đến 1.

| OBI | Ý nghĩa |
|---|---|
| Dương | Khối lượng chờ mua chiếm ưu thế |
| Gần 0 | Sổ lệnh tương đối cân bằng |
| Âm | Khối lượng chờ bán chiếm ưu thế |

OBI phản ánh trạng thái sổ lệnh tại thời điểm
quan sát, không phải dự báo chắc chắn về giá.

### 13.4. OBI có trọng số

Hệ thống sử dụng trọng số:

    w = [3, 2, 1]

Các mức giá gần giá tốt nhất được gán
trọng số lớn hơn.

### 13.5. Độ sâu sổ lệnh

Tổng khối lượng:

    Depth_volume = QB + QA

Tổng giá trị:

    Depth_value = Sum(Bi * BQi) + Sum(Ai * AQi)

Với i từ 1 đến 3.

Giá trị độ sâu được tính theo đơn vị giá
và khối lượng đang lưu trữ.

Chưa xác nhận đầy đủ đơn vị quy đổi sang VND
với nhà cung cấp dữ liệu.

### 13.6. Mô phỏng trượt giá

Giá thực hiện bình quân:

    VWAP = Sum(Pi * Qi) / Sum(Qi)

Đối với lệnh mua:

    Slippage_bps = [(VWAP - A1) / A1] * 10000

Đối với lệnh bán:

    Slippage_bps = [(B1 - VWAP) / B1] * 10000

Tỷ lệ khớp:

    Fill_ratio = Executed_quantity / Requested_quantity

Mô phỏng sử dụng tối đa ba mức giá hiện có
ở phía đối ứng của sổ lệnh.

Chỉ tiêu trượt giá trong pipeline được tính
so với giá tốt nhất cùng phía thực hiện.

Công cụ mô phỏng trên dashboard có thể trình bày
chi phí thực hiện so với giá trung tâm,
bao gồm ảnh hưởng của chênh lệch giá.

Hai cách đo cần được phân biệt khi diễn giải.

### 13.7. Dòng vốn ngoại

    Foreign_net = Foreign_buy - Foreign_sell

    Foreign_net_ratio =
        Foreign_net / (Foreign_buy + Foreign_sell) * 100

Module tính toán dòng vốn ngoại đã được xây dựng
và kiểm thử.

Tuy nhiên, dữ liệu dòng vốn ngoại chưa được
tích hợp đầy đủ vào luồng Quote hiện hành.

## 14. Liquidity Score V2

### 14.1. Công thức tổng hợp

    LS = 0.45*S + 0.45*D + 0.10*E

Trong đó:

| Thành phần | Trọng số |
|---|---:|
| Spread Score (S) | 45% |
| Depth Score (D) | 45% |
| Execution Score (E) | 10% |

Điểm tổng hợp nằm trong khoảng 0 đến 100.

OBI không trực tiếp tham gia vào công thức
điểm thanh khoản.

### 14.2. Hàm chuẩn hóa sigmoid

    sigmoid(z) = 1 / (1 + exp(-z))

Hàm biến đổi:

    z(x;l,h) =
        [2*ln(9)/(h-l)] * [x-(l+h)/2]

Điểm Spread:

    S = 100 * sigmoid(-z(spread;l_s,h_s))

Điểm Depth:

    D = 100 * sigmoid(
        z(log1p(depth);log1p(l_d),log1p(h_d))
    )

Phương pháp này giúp chuẩn hóa các chỉ tiêu
có thang đo khác nhau về cùng khoảng 0-100.

### 14.3. Điểm thực hiện lệnh

    E = 100 * f * [1 - min(1,c/10)]

Trong đó:

- f: Tỷ lệ khớp lệnh.
- c: Chi phí trượt giá tính theo basis point.
- 10: Ngưỡng trượt giá mặc định.

Nếu tỷ lệ khớp bằng 0, điểm thực hiện bằng 0.

Pipeline hiện hành sử dụng mô phỏng lệnh mua
với khối lượng mặc định 1.000 đơn vị lưu trữ
để tính thành phần Execution Score.

### 14.4. Tham số hiệu chỉnh mặc định

| Tham số | Giá trị |
|---|---:|
| Spread P10 | 10.6213 bps |
| Spread P90 | 37.1058 bps |
| Depth P10 | 1,868,200,000 |
| Depth P90 | 34,499,915,000 |
| Slippage Cap | 10 bps |

Các giá trị độ sâu sử dụng đơn vị dữ liệu
đang lưu trữ trong hệ thống.

Đây là các tham số thực nghiệm mặc định,
không phải ngưỡng thanh khoản chính thức
do cơ quan quản lý hoặc sở giao dịch công bố.

### 14.5. Phân loại điểm

Phân loại nội bộ của mô hình:

| Điểm | Nhãn |
|---|---|
| 80-100 | VERY_HIGH |
| 60 đến dưới 80 | HIGH |
| 40 đến dưới 60 | MODERATE |
| 20 đến dưới 40 | LOW |
| Dưới 20 | VERY_LOW |

Dashboard sử dụng ba nhóm trực quan:

| Điểm | Trạng thái hiển thị |
|---|---|
| 70-100 | Thanh khoản cao |
| 40 đến dưới 70 | Thanh khoản trung bình |
| Dưới 40 | Thanh khoản thấp |

Hai cách phân loại phục vụ mục đích khác nhau.

Các ngưỡng chỉ mang tính hỗ trợ diễn giải,
không phải tiêu chuẩn thị trường chính thức.

### 14.6. Xử lý thiếu dữ liệu

Với cấu hình trọng số mặc định,
mô hình yêu cầu đầy đủ các thành phần
để tạo điểm thanh khoản tổng hợp.

Nếu thiếu thành phần cần thiết:

- Điểm tổng hợp không được tạo.
- Ghi nhận mức độ đầy đủ của thành phần.
- Đánh dấu kết quả không hợp lệ.
- Không tự phân bổ lại trọng số mặc định.

## 15. Phân tích thanh khoản lịch sử

Hệ thống sử dụng dữ liệu theo khung thời gian
5 phút để so sánh thanh khoản.

Phương pháp tổng quát:

1. Tổng hợp chỉ tiêu theo từng cổ phiếu.
2. Xác định khung giờ giao dịch tương ứng.
3. Sử dụng các phiên lịch sử có dữ liệu.
4. So sánh cùng cổ phiếu và cùng khung giờ.
5. Tổng hợp kết quả trên tập cổ phiếu phù hợp.

Việc so sánh cùng khung giờ giúp hạn chế
ảnh hưởng của đặc điểm thanh khoản trong phiên.

Dashboard sử dụng tối đa năm phiên lịch sử
có dữ liệu để xây dựng nhóm so sánh.

Một cổ phiếu cần tối thiểu ba phiên phù hợp
để tham gia so sánh lịch sử.

Các chỉ tiêu tổng hợp yêu cầu tối thiểu
20 cổ phiếu phù hợp theo logic hiện hành.

Không tự bổ sung dữ liệu thị trường
cho các khoảng thời gian bị thiếu.

Nhóm phiên dùng để so sánh trên dashboard
có thể khác nhóm phiên dùng để hiệu chỉnh
mô hình trong nghiên cứu thực nghiệm.

## 16. Cơ sở dữ liệu

Hệ thống sử dụng SQLite.

Đường dẫn cơ sở dữ liệu mặc định:

    data/vn30_liquidity.db

Các bảng chính:

| Bảng | Chức năng |
|---|---|
| market_snapshots | Lưu snapshot sổ lệnh |
| liquidity_metrics | Lưu chỉ tiêu tài chính |
| ssi_quote_events | Lưu sự kiện Quote |
| anomaly_baselines | Cấu trúc lưu baseline phân tích bất thường |
| liquidity_alerts | Cấu trúc lưu cảnh báo |
| database_metadata | Thông tin quản lý cơ sở dữ liệu |

Các bảng anomaly_baselines và liquidity_alerts
thuộc thiết kế mở rộng, chưa được xác nhận
vận hành đầy đủ trong pipeline hiện hành.

### 16.1. Quản lý dữ liệu trùng lặp

Snapshot được xác định theo tổ hợp:

    symbol + timestamp + data_source

Cơ chế cập nhật snapshot và lưu sự kiện
được tách riêng.

Nhiều sự kiện có thể tương ứng với cùng
một khóa snapshot.

### 16.2. Quản lý thời gian

- Dữ liệu được chuẩn hóa thời gian khi lưu trữ.
- Dashboard hiển thị theo múi giờ Việt Nam.
- Múi giờ phân tích: Asia/Ho_Chi_Minh.
- UTC+7.

Một số trường hợp timestamp không hợp lệ
có thể sử dụng thời điểm tiếp nhận thay thế
theo logic chuẩn hóa hiện tại.

Đây là giới hạn cần cải thiện về nguồn gốc
và độ chính xác của thời gian dữ liệu.

### 16.3. Từ điển dữ liệu

Xem chi tiết tại:

[DATA_DICTIONARY.md](DATA_DICTIONARY.md)

## 17. Kiểm chứng mô hình

### 17.1. Phân chia dữ liệu

Các phiên hiệu chỉnh:

- 19/11/2026.
- 23/11/2026.
- 25/11/2026.
- 26/11/2026.
- 27/11/2026.

Phiên đánh giá:

- 30/11/2026.

Phiên 20/11/2026 không được sử dụng trong
tập hiệu chỉnh do mức độ đầy đủ dữ liệu thấp.

### 17.2. Phương pháp kiểm chứng

- Phân chia dữ liệu theo thời gian.
- Tổng hợp dữ liệu theo phút.
- Hiệu chỉnh tham số từ dữ liệu lịch sử.
- Đánh giá khả năng thực hiện lệnh mô phỏng
  tại thời điểm tương lai gần.
- Tính tương quan thứ hạng Spearman.
- So sánh các cấu hình mô hình.
- Phân tích độ nhạy trọng số.

### 17.3. Kịch bản đánh giá

| Chiều giao dịch | Khối lượng mô phỏng |
|---|---:|
| BUY | 5,000 |
| BUY | 10,000 |
| SELL | 5,000 |
| SELL | 10,000 |

Khối lượng sử dụng đơn vị dữ liệu lưu trữ.

Các chỉ tiêu đánh giá:

- Tỷ lệ khớp lệnh.
- Chi phí trượt giá.
- Tương quan trên tập dữ liệu tổng hợp.
- Tương quan theo từng cổ phiếu.

Chi phí trượt giá trong nghiên cứu được đánh giá
trên các trường hợp mô phỏng khớp toàn bộ.

### 17.4. Kết quả nghiên cứu

Cấu hình hiệu chỉnh thử nghiệm cải thiện
tương quan tổng hợp trong 8/8 kịch bản
so với cấu hình mặc định.

Khi đánh giá tương quan theo từng cổ phiếu,
mức cải thiện ghi nhận ở 5/8 kịch bản.

Kết quả này mang tính kiểm chứng sơ bộ,
không phải tỷ lệ dự báo chính xác.

Phiên đánh giá đã được xem xét trong quá trình
nghiên cứu nên chưa phải tập kiểm định
độc lập hoàn toàn.

Cấu hình mặc định vẫn được sử dụng
trong pipeline hiện hành.

### 17.5. Chạy kiểm chứng

Khi đã có dữ liệu phù hợp:

    .\.venv\Scripts\python.exe model_validation.py

Kết quả nghiên cứu được lưu dưới dạng CSV
trong thư mục validation_results theo cấu hình
của script kiểm chứng.

## 18. Kiểm thử phần mềm

Bộ kiểm thử hiện hành gồm 136 trường hợp.

Kết quả ghi nhận ngày 01/12/2026:

| Module | Tests | Passed | Failed |
|---|---:|---:|---:|
| Finance Engine | 52 | 52 | 0 |
| Liquidity Score V2 | 39 | 39 | 0 |
| SSI REST Client | 20 | 20 | 0 |
| SSI Authentication | 15 | 15 | 0 |
| SSI Pipeline | 9 | 9 | 0 |
| Data Collector | 1 | 1 | 0 |
| Total | 136 | 136 | 0 |

Kết quả terminal:

```text
collected 136 items

136 passed in 1.47s
```

### 18.1. Chạy toàn bộ bộ kiểm thử

    .\.venv\Scripts\python.exe -m pytest tests -v

### 18.2. Kiểm thử riêng từng module

Finance Engine:

    .\.venv\Scripts\python.exe -m pytest tests/test_finance.py -v

Liquidity Score V2:

    .\.venv\Scripts\python.exe -m pytest tests/test_analytics.py -v

SSI Authentication:

    .\.venv\Scripts\python.exe -m pytest tests/test_auth.py -v

SSI REST Client:

    .\.venv\Scripts\python.exe -m pytest tests/test_client.py -v

SSI Pipeline:

    .\.venv\Scripts\python.exe -m pytest tests/test_ssi_pipeline.py -v

### 18.3. Xuất kết quả kiểm thử

Dạng văn bản:

    .\.venv\Scripts\python.exe -m pytest tests -v | Tee-Object -FilePath test_results.txt

Dạng JUnit XML:

    .\.venv\Scripts\python.exe -m pytest tests --junitxml=test_results.xml

### 18.4. Phạm vi kiểm thử

- Công thức tài chính.
- Logic tính điểm thanh khoản.
- Dữ liệu thiếu và bất hợp lệ.
- Lưu trữ và truy xuất SQLite.
- Xử lý dữ liệu trùng lặp.
- Xác thực SSI bằng Mock.
- REST API Client bằng Mock.
- Xử lý lỗi HTTP.
- Tính nhất quán giữa các chỉ tiêu.

Tỷ lệ PASS 100% không đồng nghĩa với
độ bao phủ mã nguồn 100%.

Các test không thay thế kiểm thử kết nối
API thật, kiểm thử tải lớn hoặc kiểm thử
giao diện toàn diện.

Xem báo cáo chi tiết:

[TEST_REPORT.md](TEST_REPORT.md)

## 19. Quản lý môi trường và thư viện

Dự án sử dụng hai file quản lý thư viện:

### requirements.txt

Danh sách các thư viện chính và phạm vi
phiên bản tương thích.

### requirements-lock.txt

Danh sách phiên bản thư viện được ghi nhận
từ môi trường Python đã thiết lập.

Ưu tiên sử dụng requirements-lock.txt
để hỗ trợ tái lập môi trường.

Kiểm tra thư viện:

    .\.venv\Scripts\python.exe -m pip check

Cập nhật file lock khi có thay đổi
môi trường đã được kiểm chứng:

    .\.venv\Scripts\python.exe -m pip freeze | Set-Content -Encoding ascii requirements-lock.txt

File lock hỗ trợ tái lập môi trường nhưng
không đảm bảo tương thích tuyệt đối với
mọi hệ điều hành và phiên bản Python.

Không cần sao chép thư mục .venv
sang máy tính khác.

## 20. Bảo mật và quản lý dữ liệu

### 20.1. Thông tin xác thực

- Sử dụng biến môi trường.
- Không ghi API Key trực tiếp trong mã nguồn.
- Không ghi API Secret trực tiếp trong mã nguồn.
- Không công khai access token.
- Không chia sẻ file .env.
- Không sử dụng thông tin xác thực thật trong test.

### 20.2. Quyền truy cập API

REST Client hiện hành tập trung vào
truy xuất dữ liệu thị trường.

Không triển khai chức năng:

- Đặt lệnh giao dịch thật.
- Hủy lệnh giao dịch thật.
- Chuyển tiền.
- Thay đổi tài sản tài khoản.

### 20.3. File không đưa vào Git hoặc ZIP công khai

- .env chứa thông tin xác thực.
- .venv.
- __pycache__.
- .pytest_cache.
- File log có thông tin nhạy cảm.
- File sao lưu không cần thiết.
- Dữ liệu thô có giới hạn chia sẻ.
- Cơ sở dữ liệu lớn không cần thiết.
- File SQLite WAL và SHM đang hoạt động.

.gitignore chỉ hỗ trợ loại trừ file khỏi Git.

Cần kiểm tra riêng nội dung ZIP trước khi nộp.

Dữ liệu thị trường chỉ được chia sẻ
khi phù hợp với quyền sử dụng dữ liệu
của nhà cung cấp.

## 21. Xử lý lỗi thường gặp

### 21.1. Python không được nhận diện

Kiểm tra:

    python --version

Hoặc:

    py -3.12 --version

Cài đặt Python 3.12 nếu chưa có.

### 21.2. Thiếu thư viện

Cài đặt lại trong Virtual Environment:

    .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

### 21.3. Xung đột thư viện

Kiểm tra:

    .\.venv\Scripts\python.exe -m pip check

Nếu môi trường không tương thích,
tạo lại Virtual Environment riêng
và cài đặt từ file lock.

### 21.4. Dashboard không có dữ liệu

Kiểm tra:

- Cơ sở dữ liệu có tồn tại không.
- Cơ sở dữ liệu có bản ghi hợp lệ không.
- Pipeline có đang hoạt động không.
- Nguồn dữ liệu có đúng SSI không.
- Thời điểm dữ liệu gần nhất.
- Điều kiện lọc dữ liệu của dashboard.

### 21.5. API trả về HTTP 401

Kiểm tra:

- API Key.
- API Secret.
- Quyền truy cập API.
- Thời hạn access token.

REST Client có cơ chế làm mới token
và thử lại một lần khi gặp HTTP 401.

### 21.6. API trả về HTTP 429

Giảm tần suất gửi yêu cầu.

Tuân thủ giới hạn của nhà cung cấp.

REST Client hiện phát hiện lỗi HTTP 429
nhưng chưa có cơ chế backoff tự động.

### 21.7. Cổng Streamlit đang được sử dụng

Khởi động với cổng khác:

    .\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502

### 21.8. Test không chạy được

Đảm bảo đang đứng tại thư mục gốc dự án.

Sử dụng Python trong .venv:

    .\.venv\Scripts\python.exe -m pytest tests -v

Một số script thử nghiệm ngoài thư mục tests
thuộc kiến trúc cũ và không nằm trong phạm vi
bộ 136 test hiện hành.

## 22. Giới hạn của hệ thống

### 22.1. Giới hạn dữ liệu

- Chỉ quan sát ba mức giá mua và bán.
- Không đại diện toàn bộ sổ lệnh.
- Dữ liệu có một số khoảng thời gian thiếu.
- Số phiên lịch sử còn hạn chế.
- Chưa xác minh đầy đủ đơn vị giá và khối lượng.
- Dữ liệu giao dịch thực tế chưa tích hợp đầy đủ.
- Dữ liệu dòng vốn ngoại chưa tích hợp đầy đủ.
- Cần cải thiện xử lý timestamp không hợp lệ.

### 22.2. Giới hạn mô hình

- Liquidity Score V2 là mô hình thực nghiệm.
- Trọng số còn mang tính nghiên cứu.
- Các ngưỡng phân loại không phải tiêu chuẩn chính thức.
- Kết quả kiểm chứng chưa hoàn toàn độc lập.
- Không phản ánh đầy đủ thứ tự ưu tiên khớp lệnh.
- Không phản ánh đầy đủ độ trễ giao dịch.
- Không mô phỏng toàn bộ biến động sổ lệnh.
- Chưa bao gồm đầy đủ phí giao dịch và thuế.
- Không dự báo chắc chắn biến động giá cổ phiếu.

### 22.3. Giới hạn kỹ thuật

- Chưa kiểm thử tải lớn.
- Chưa đo lường Code Coverage.
- Chưa kiểm thử giao diện tự động toàn diện.
- Chưa kiểm chứng đầy đủ vận hành liên tục.
- SQLite có giới hạn khi mở rộng quy mô.
- Chưa triển khai backoff tự động cho HTTP 429.
- Một số module Analytics cũ chưa tương thích
  với kiến trúc hiện hành.
- Một số script cũ chưa được kiểm thử lại.

### 22.4. Giới hạn phạm vi học thuật

Phiên bản hiện hành sử dụng SSI FastConnect
làm nguồn dữ liệu vận hành chính.

Việc đáp ứng yêu cầu của học phần liên quan
đến VPBankS NEO API cần được xác nhận
theo quy định của giảng viên.

## 23. Hướng phát triển

### Dữ liệu

- Mở rộng số phiên giao dịch lịch sử.
- Tích hợp dữ liệu giao dịch khớp lệnh.
- Xác minh đơn vị dữ liệu.
- Cải thiện quản lý chất lượng timestamp.
- Nâng cấp quản lý danh mục VN30 theo thời gian.

### Tài chính

- Hiệu chỉnh mô hình theo từng cổ phiếu.
- Hiệu chỉnh theo từng khung giờ giao dịch.
- Mở rộng kiểm định ngoài mẫu.
- Nghiên cứu ngưỡng cảnh báo thích ứng.
- Phân tích thanh khoản theo trạng thái thị trường.
- Mở rộng mô phỏng chi phí thực hiện lệnh.

### Công nghệ

- Tối ưu tốc độ truy vấn.
- Nghiên cứu PostgreSQL hoặc TimescaleDB.
- Hoàn thiện hệ thống cảnh báo.
- Cải thiện giao diện trên thiết bị di động.
- Nghiên cứu triển khai trên máy chủ từ xa.

### Kiểm thử

- Bổ sung kiểm thử WebSocket.
- Bổ sung kiểm thử kết nối lại.
- Đo lường Code Coverage.
- Kiểm thử tải lớn.
- Kiểm thử giao diện.
- Tích hợp CI/CD.
- Hoàn thiện kiểm thử bảo mật.

## 24. Tài liệu dự án

| Tài liệu | Nội dung |
|---|---|
| [README.md](README.md) | Tổng quan và hướng dẫn vận hành |
| [DATA_DICTIONARY.md](DATA_DICTIONARY.md) | Từ điển dữ liệu |
| [TEST_REPORT.md](TEST_REPORT.md) | Báo cáo kiểm thử |
| [CHANGELOG.md](CHANGELOG.md) | Lịch sử phát triển |
| [requirements.txt](requirements.txt) | Danh sách thư viện |
| [requirements-lock.txt](requirements-lock.txt) | Phiên bản thư viện đã cố định |
| [.env.example](.env.example) | Mẫu cấu hình môi trường |
| [setup.bat](setup.bat) | Script cài đặt |
| [run_dashboard.bat](run_dashboard.bat) | Script khởi động |

## 25. Lịch sử phiên bản

Phiên bản hiện hành:

    v1.0.0 - Academic Release

Ngày ghi nhận:

    01/12/2026

Các thay đổi chính:

- Tích hợp SSI FastConnect.
- Xây dựng pipeline dữ liệu.
- Phát triển Liquidity Score V2.
- Nâng cấp giao diện Financial Terminal.
- Bổ sung kiểm chứng thực nghiệm.
- Hoàn thiện bộ kiểm thử 136 trường hợp.
- Chuẩn hóa tài liệu và môi trường cài đặt.

Xem chi tiết:

[CHANGELOG.md](CHANGELOG.md)

Phiên bản v1.0.0 là quy ước phục vụ
nghiệm thu đồ án, không hàm ý đã phát hành
thương mại hoặc đã tạo Git tag.

## 26. Tài liệu tham khảo

Almgren, R., & Chriss, N. (2001).
Optimal execution of portfolio transactions.
The Journal of Risk, 3(2), 5-39.
https://doi.org/10.21314/JOR.2001.041

Harris, L. (2003).
Trading and exchanges: Market microstructure
for practitioners.
Oxford University Press.

Kyle, A. S. (1985).
Continuous auctions and insider trading.
Econometrica, 53(6), 1315-1335.
https://doi.org/10.2307/1913210

O'Hara, M. (1995).
Market microstructure theory.
Blackwell Publishers.

SSI Securities Corporation. (n.d.).
SSI developer documentation.
https://developers.ssi.com.vn/

Streamlit. (n.d.).
Streamlit documentation.
https://docs.streamlit.io/

Plotly. (n.d.).
Plotly Python documentation.
https://plotly.com/python/

Python Software Foundation. (n.d.).
Python documentation.
https://docs.python.org/3/

SQLite. (n.d.).
SQLite documentation.
https://www.sqlite.org/docs.html

pytest. (n.d.).
pytest documentation.
https://docs.pytest.org/

Các tài liệu về cấu trúc vi mô thị trường
là nền tảng lý thuyết tham khảo.

Chúng không trực tiếp xác nhận trọng số
hoặc ngưỡng hiệu chỉnh riêng của Liquidity Score V2.

## 27. Thông tin học thuật

| Hạng mục | Nội dung |
|---|---|
| Trường | Đại học Kinh tế - Luật |
| Khoa | Tài chính - Ngân hàng |
| Học phần | Gói phần mềm ứng dụng cho tài chính 1 |
| Năm học | 2026-2027 |
| Tên đồ án | VN30 Liquidity Radar |
| Sinh viên | [Trần Nguyễn Ngọc Ly] |
| MSSV | [K244141628] |
| Giảng viên | [Ngô Phú Thanh] |
| Phiên bản | 1.0.0 - Academic Release |

## 28. Tuyên bố miễn trừ trách nhiệm

VN30 Liquidity Radar được phát triển phục vụ
mục đích học tập, nghiên cứu và hỗ trợ
phân tích tài chính.

Các chỉ tiêu và điểm thanh khoản không phải
khuyến nghị mua, bán hoặc nắm giữ chứng khoán.

Kết quả mô phỏng không đảm bảo khả năng
thực hiện giao dịch thực tế.

Người dùng cần tự đánh giá rủi ro và chịu
trách nhiệm đối với quyết định đầu tư.

Hệ thống không thực hiện giao dịch thật.

---

# VN30 LIQUIDITY RADAR

Market Microstructure | Liquidity Analytics |
Financial Technology

**Version:** 1.0.0

**Release:** Academic Release

**Data Provider:** SSI FastConnect API

**Test Status:** 136/136 PASSED

**Last Updated:** 01/12/2026

## Offline submission edition - 2026

The FINAL edition supports offline dashboard operation
without SSI API credentials.

Windows setup:
1. Run setup.bat.
2. Place the authorized historical SQLite database at
   data/vn30_liquidity.db.
3. Run run_dashboard.bat.
4. Open http://localhost:8503.

The dashboard uses historical SSI snapshots, not live data.

Market databases and research datasets are excluded
from GitHub pending data redistribution permission.

Validation charts require the corresponding research
files in validation_results/.

Latest automated test results:
- 136/136 tests passed.
- Python 3.12.6.
- pytest 9.2.0.
- Windows environment.

This project is for academic research and educational
purposes only. It does not execute real trading orders.
