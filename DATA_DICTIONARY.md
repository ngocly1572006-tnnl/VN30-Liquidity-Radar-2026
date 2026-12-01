
# VN30 LIQUIDITY RADAR — DATA DICTIONARY

## 1. Tổng quan

Tài liệu mô tả cấu trúc dữ liệu, kiểu dữ liệu, nguồn gốc, đơn vị đo lường, phương pháp tính toán và ý nghĩa tài chính của các biến được sử dụng trong hệ thống VN30 Liquidity Radar.

| Thuộc tính | Thông tin |
|---|---|
| Tên hệ thống | VN30 Liquidity Radar |
| Nguồn dữ liệu vận hành | SSI FastConnect API V3 |
| Phương thức thu thập | WebSocket |
| Phạm vi | 30 cổ phiếu thuộc danh mục VN30 được cấu hình |
| Loại dữ liệu | Order Book Quotes |
| Độ sâu quan sát | 3 mức giá mua và 3 mức giá bán |
| Cơ sở dữ liệu | SQLite |
| Schema version | 1 |
| Múi giờ phân tích | Asia/Ho_Chi_Minh (UTC+7) |
| Tần suất tiếp nhận | Theo sự kiện thị trường |
| Tần suất tổng hợp nghiên cứu | 1 phút và 5 phút |
| Ngày cập nhật tài liệu | 01/12/2026 |

---

## 2. Quy ước dữ liệu

### 2.1. Kiểu dữ liệu

| Kiểu dữ liệu | Ý nghĩa |
|---|---|
| INTEGER | Số nguyên |
| REAL | Số thực |
| TEXT | Chuỗi ký tự |
| NULL | Không có dữ liệu hoặc không xác định |
| JSON | Dữ liệu cấu trúc được lưu dưới dạng TEXT |
| Boolean flag | Giá trị INTEGER bằng 0 hoặc 1 |

### 2.2. Đơn vị đo lường

| Đơn vị | Ý nghĩa |
|---|---|
| Price unit | Đơn vị giá sau chuẩn hóa |
| Volume unit | Đơn vị khối lượng dữ liệu nguồn |
| Value unit | Đơn vị giá nhân với đơn vị khối lượng |
| bps | Điểm cơ bản |
| % | Phần trăm |
| Ratio | Tỷ lệ không có đơn vị |
| Score | Điểm trên thang 0–100 |
| Timestamp | Thời điểm dữ liệu |

Quy đổi:

- 1 bps = 0,01%.
- 100 bps = 1%.
- Tỷ lệ 0,8 tương ứng 80%.

Đơn vị giá và khối lượng chính thức của SSI cần được xác nhận trước khi diễn giải các đại lượng tuyệt đối theo VND hoặc số cổ phiếu.

### 2.3. Quy ước dữ liệu thiếu

NULL không đồng nghĩa với 0.

- NULL: Không có dữ liệu hoặc không xác định.
- 0: Giá trị bằng 0 được ghi nhận hoặc tính toán hợp lệ.

Không tự động thay thế dữ liệu thiếu bằng 0.

Không tạo dữ liệu thị trường giả để lấp đầy các khoảng thời gian thiếu dữ liệu.

---

## 3. Nguồn dữ liệu

### 3.1. Nhà cung cấp

SSI Securities Corporation — SSI FastConnect API V3.

Tài liệu kỹ thuật:

https://developers.ssi.com.vn/

### 3.2. Kết nối WebSocket

Endpoint mặc định:

`wss://stream.ssi.com.vn/ws/v3`

Định dạng chủ đề đăng ký:

`quote.{symbol}@tick`

Ví dụ:

- quote.FPT@tick
- quote.VIC@tick
- quote.VNM@tick

Hệ thống đăng ký các mã cổ phiếu thuộc danh mục VN30 được cấu hình.

Dữ liệu quote được sử dụng làm đầu vào chính cho pipeline tính toán thanh khoản.

### 3.3. Phân loại dữ liệu

| Nhóm | Nguồn |
|---|---|
| Giá mua và giá bán | SSI WebSocket |
| Khối lượng chờ mua và bán | SSI WebSocket |
| Thời gian sự kiện | Dữ liệu nguồn và bộ chuẩn hóa |
| Thời gian tiếp nhận | Hệ thống thu thập |
| Chỉ tiêu thanh khoản | Finance Engine |
| Điểm thanh khoản | Liquidity Score V2 |
| Tham chiếu lịch sử | Dữ liệu SQLite |
| Kết quả kiểm định | Model Validation |

---

## 4. Cấu trúc cơ sở dữ liệu

Đường dẫn mặc định:

`data/vn30_liquidity.db`

### 4.1. Danh sách bảng

| Bảng | Chức năng |
|---|---|
| market_snapshots | Lưu trạng thái sổ lệnh |
| liquidity_metrics | Lưu chỉ tiêu tài chính |
| ssi_quote_events | Lưu lịch sử sự kiện SSI |
| anomaly_baselines | Lưu tham chiếu bất thường |
| liquidity_alerts | Lưu cảnh báo thanh khoản |
| database_metadata | Lưu thông tin cơ sở dữ liệu |

Ba bảng chính của pipeline SSI hiện tại:

- market_snapshots
- liquidity_metrics
- ssi_quote_events

Các bảng anomaly_baselines và liquidity_alerts thuộc cấu trúc hỗ trợ phân tích mở rộng. Sự tồn tại của bảng không đồng nghĩa với việc chức năng tương ứng đã được tích hợp đầy đủ vào dashboard hiện tại.

### 4.2. Quan hệ dữ liệu

```mermaid
erDiagram
    MARKET_SNAPSHOTS ||--o| LIQUIDITY_METRICS : contains
    MARKET_SNAPSHOTS ||--o{ SSI_QUOTE_EVENTS : references

    MARKET_SNAPSHOTS {
        INTEGER snapshot_id PK
        TEXT symbol
        TEXT timestamp
        TEXT data_source
        INTEGER snapshot_valid
    }

    LIQUIDITY_METRICS {
        INTEGER metric_id PK
        INTEGER snapshot_id FK
        REAL relative_spread_bps
        REAL obi
        REAL total_depth_value
        REAL liquidity_score
    }

    SSI_QUOTE_EVENTS {
        INTEGER event_id PK
        INTEGER snapshot_id FK
        TEXT timestamp
        TEXT snapshot_json
        TEXT metrics_json
    }
```

---

## 5. Bảng market_snapshots

Bảng lưu trạng thái sổ lệnh đã được chuẩn hóa.

### 5.1. Biến định danh

| Tên biến | Kiểu | Nguồn | Mô tả |
|---|---|---|---|
| snapshot_id | INTEGER | SQLite | Khóa chính tự tăng |
| symbol | TEXT | SSI | Mã cổ phiếu |
| timestamp | TEXT | SSI/Normalizer | Thời điểm snapshot |
| data_source | TEXT | Pipeline | Nguồn dữ liệu |
| snapshot_valid | INTEGER | Collector | Trạng thái hợp lệ |
| collected_at | TEXT | SQLite | Thời điểm ghi nhận |

Khóa duy nhất:

`UNIQUE(symbol, timestamp, data_source)`

Mỗi tổ hợp mã cổ phiếu, thời gian và nguồn dữ liệu chỉ có một snapshot trong bảng này.

### 5.2. Giá mua

| Tên biến | Kiểu | Đơn vị | Mô tả |
|---|---|---|---|
| bid1 | REAL | Price unit | Giá mua tốt nhất |
| bid2 | REAL | Price unit | Giá mua mức 2 |
| bid3 | REAL | Price unit | Giá mua mức 3 |

Điều kiện:

`bid1 > bid2 > bid3 > 0`

### 5.3. Giá bán

| Tên biến | Kiểu | Đơn vị | Mô tả |
|---|---|---|---|
| ask1 | REAL | Price unit | Giá bán tốt nhất |
| ask2 | REAL | Price unit | Giá bán mức 2 |
| ask3 | REAL | Price unit | Giá bán mức 3 |

Điều kiện:

`0 < ask1 < ask2 < ask3`

Điều kiện bổ sung:

`bid1 <= ask1`

### 5.4. Khối lượng chờ mua

| Tên biến | Kiểu | Đơn vị | Mô tả |
|---|---|---|---|
| bid_volume1 | INTEGER | Volume unit | Khối lượng chờ mua mức 1 |
| bid_volume2 | INTEGER | Volume unit | Khối lượng chờ mua mức 2 |
| bid_volume3 | INTEGER | Volume unit | Khối lượng chờ mua mức 3 |

### 5.5. Khối lượng chờ bán

| Tên biến | Kiểu | Đơn vị | Mô tả |
|---|---|---|---|
| ask_volume1 | INTEGER | Volume unit | Khối lượng chờ bán mức 1 |
| ask_volume2 | INTEGER | Volume unit | Khối lượng chờ bán mức 2 |
| ask_volume3 | INTEGER | Volume unit | Khối lượng chờ bán mức 3 |

Các biến khối lượng phải không âm.

Tổng khối lượng hiển thị của hai bên phải lớn hơn 0 để đáp ứng điều kiện tính toán độ sâu.

### 5.6. Giao dịch nhà đầu tư nước ngoài

| Tên biến | Kiểu | Đơn vị | Mô tả |
|---|---|---|---|
| foreign_buy_volume | INTEGER | Volume unit | Khối lượng mua nước ngoài |
| foreign_sell_volume | INTEGER | Volume unit | Khối lượng bán nước ngoài |

Đây là các trường tùy chọn trong cấu trúc dữ liệu.

Pipeline quote SSI hiện tại không sử dụng hai trường này làm đầu vào bắt buộc. Các trường có thể nhận giá trị NULL.

### 5.7. Nguồn dữ liệu

| Giá trị | Ý nghĩa |
|---|---|
| SSI | Dữ liệu SSI |
| VPBANKS | Dữ liệu VPBankS nếu có |
| SIMULATED | Dữ liệu mô phỏng |
| UNKNOWN | Nguồn chưa xác định |

Các giá trị trên mô tả quy ước nguồn dữ liệu của hệ thống, không khẳng định tất cả nguồn đang được sử dụng trong phiên bản vận hành hiện tại.

### 5.8. Trạng thái hợp lệ

| snapshot_valid | Ý nghĩa |
|---|---|
| 1 | Snapshot được đánh dấu hợp lệ |
| 0 | Snapshot không hợp lệ |

Trạng thái hợp lệ không đảm bảo dữ liệu nguồn hoàn toàn chính xác hoặc không có độ trễ.

---

## 6. Bảng liquidity_metrics

Bảng lưu các chỉ tiêu tài chính được tính từ snapshot.

### 6.1. Biến định danh

| Tên biến | Kiểu | Mô tả |
|---|---|---|
| metric_id | INTEGER | Khóa chính tự tăng |
| snapshot_id | INTEGER | Khóa ngoại tham chiếu snapshot |
| calculated_at | TEXT | Thời điểm ghi nhận kết quả tính toán |

Mỗi snapshot có tối đa một bản ghi chỉ tiêu trong bảng liquidity_metrics.

### 6.2. Nhóm chênh lệch giá

| Tên biến | Kiểu | Đơn vị | Ý nghĩa |
|---|---|---|---|
| mid_price | REAL | Price unit | Giá trung điểm |
| absolute_spread | REAL | Price unit | Chênh lệch giá tuyệt đối |
| relative_spread_bps | REAL | bps | Chênh lệch giá tương đối |

Công thức:

$$
M=\frac{A_1+B_1}{2}
$$

$$
Spread=A_1-B_1
$$

$$
Spread_{bps}=\frac{A_1-B_1}{M}\times10^4
$$

Ý nghĩa tài chính:

Chênh lệch giá thấp thường phản ánh điều kiện giao dịch thuận lợi hơn khi các yếu tố khác không đổi.

Module tính toán:

`src/finance/spread.py`

### 6.3. Nhóm mất cân bằng sổ lệnh

| Tên biến | Kiểu | Đơn vị | Phạm vi |
|---|---|---|---|
| obi | REAL | Ratio | [-1, 1] |
| weighted_obi | REAL | Ratio | [-1, 1] |

Công thức:

$$
OBI=\frac{Q_B-Q_A}{Q_B+Q_A}
$$

OBI có trọng số:

$$
OBI_w=
\frac{\sum w_iQ_{B,i}-\sum w_iQ_{A,i}}
{\sum w_iQ_{B,i}+\sum w_iQ_{A,i}}
$$

Trọng số mặc định:

`w = (3, 2, 1)`

Diễn giải:

| Giá trị | Ý nghĩa |
|---|---|
| OBI > 0 | Khối lượng chờ mua lớn hơn |
| OBI = 0 | Hai bên cân bằng |
| OBI < 0 | Khối lượng chờ bán lớn hơn |

OBI phản ánh thanh khoản đang hiển thị, không phải khối lượng giao dịch đã thực hiện hoặc tín hiệu chắc chắn về biến động giá.

Module:

`src/finance/obi.py`

### 6.4. Nhóm độ sâu theo khối lượng

| Tên biến | Kiểu | Đơn vị | Ý nghĩa |
|---|---|---|---|
| bid_depth_volume | REAL | Volume unit | Tổng khối lượng chờ mua |
| ask_depth_volume | REAL | Volume unit | Tổng khối lượng chờ bán |
| total_depth_volume | REAL | Volume unit | Tổng khối lượng hai bên |

Công thức:

$$
Q_B=\sum_{i=1}^{3}Q_{B,i}
$$

$$
Q_A=\sum_{i=1}^{3}Q_{A,i}
$$

$$
Q=Q_B+Q_A
$$

### 6.5. Nhóm độ sâu theo giá trị

| Tên biến | Kiểu | Đơn vị | Ý nghĩa |
|---|---|---|---|
| bid_depth_value | REAL | Value unit | Giá trị thanh khoản chờ mua |
| ask_depth_value | REAL | Value unit | Giá trị thanh khoản chờ bán |
| total_depth_value | REAL | Value unit | Tổng giá trị độ sâu |

Công thức:

$$
D_B=\sum_{i=1}^{3}B_iQ_{B,i}
$$

$$
D_A=\sum_{i=1}^{3}A_iQ_{A,i}
$$

$$
D=D_B+D_A
$$

Không diễn giải giá trị độ sâu là VND khi chưa xác nhận đầy đủ đơn vị giá và khối lượng nguồn.

### 6.6. Nhóm tỷ lệ độ sâu

| Tên biến | Kiểu | Đơn vị | Ý nghĩa |
|---|---|---|---|
| depth_ratio | REAL | Ratio | Tỷ lệ độ sâu mua/bán |
| depth_imbalance | REAL | Ratio | Mất cân bằng độ sâu |

Công thức:

$$
DepthRatio=\frac{Q_B}{Q_A}
$$

Nếu QA bằng 0, depth_ratio không xác định và nhận giá trị NULL.

$$
DepthImbalance=\frac{Q_B-Q_A}{Q_B+Q_A}
$$

Depth imbalance và OBI không trọng số sử dụng cùng công thức trên cùng dữ liệu khối lượng.

Module tính toán độ sâu:

`src/finance/depth.py`

### 6.7. Nhóm dòng vốn nước ngoài

| Tên biến | Kiểu | Đơn vị | Ý nghĩa |
|---|---|---|---|
| foreign_net_volume | REAL | Volume unit | Khối lượng mua ròng |
| foreign_total_volume | REAL | Volume unit | Tổng khối lượng mua và bán |
| foreign_net_ratio | REAL | % | Tỷ lệ mua bán ròng |

Công thức:

$$
ForeignNet=ForeignBuy-ForeignSell
$$

$$
ForeignTotal=ForeignBuy+ForeignSell
$$

$$
ForeignNetRatio=
\frac{ForeignNet}{ForeignTotal}\times100
$$

Nếu tổng khối lượng bằng 0, tỷ lệ mua bán ròng không xác định.

Các biến này được hỗ trợ bởi module tài chính nhưng chưa được tính trực tiếp trong pipeline quote SSI hiện tại.

Module:

`src/finance/foreign_flow.py`

### 6.8. Nhóm khả năng thực hiện lệnh

| Tên biến | Kiểu | Đơn vị | Ý nghĩa |
|---|---|---|---|
| slippage_bps | REAL | bps | Trượt giá mô phỏng |
| slippage_fill_ratio | REAL | Ratio | Tỷ lệ khớp mô phỏng |
| slippage_fully_filled | INTEGER | Flag | Trạng thái khớp đầy đủ |

Công thức giá thực hiện bình quân:

$$
P_{avg}=\frac{\sum P_iq_i}{\sum q_i}
$$

Trượt giá lệnh mua:

$$
Slippage_{buy}=
\frac{P_{avg}-A_1}{A_1}\times10^4
$$

Trượt giá lệnh bán:

$$
Slippage_{sell}=
\frac{B_1-P_{avg}}{B_1}\times10^4
$$

Tỷ lệ khớp:

$$
FillRatio=\frac{Q_{filled}}{Q_{requested}}
$$

Quy ước:

- Fill ratio bằng 1: Khớp toàn bộ.
- Fill ratio nằm giữa 0 và 1: Khớp một phần.
- Fill ratio bằng 0: Không có khối lượng thực hiện.

Kịch bản mặc định của pipeline:

| Tham số | Giá trị |
|---|---|
| Chiều giao dịch | BUY |
| Khối lượng yêu cầu | 1.000 đơn vị |
| Số mức giá | 3 |
| Giá tham chiếu | Ask1 |

Các kết quả được lưu trong liquidity_metrics phản ánh kịch bản mặc định của pipeline tại thời điểm tính toán.

Kịch bản mô phỏng tương tác trên dashboard có thể sử dụng chiều giao dịch, quy mô lệnh hoặc giá tham chiếu khác.

Không xem kết quả mô phỏng là giao dịch đã thực hiện.

Module:

`src/finance/slippage.py`

### 6.9. Nhóm điểm thanh khoản

| Tên biến | Kiểu | Phạm vi | Ý nghĩa |
|---|---|---|---|
| liquidity_score | REAL | [0, 100] | Điểm thanh khoản tổng hợp |
| liquidity_label | TEXT | Nhãn | Phân loại nội bộ |
| spread_score | REAL | [0, 100] | Điểm chênh lệch giá |
| depth_score | REAL | [0, 100] | Điểm độ sâu |
| slippage_score | REAL | [0, 100] | Điểm khả năng thực hiện lệnh |
| weight_coverage | REAL | [0, 1] | Độ phủ trọng số |
| liquidity_is_valid | INTEGER | 0 hoặc 1 | Trạng thái hợp lệ của điểm |

Công thức tổng hợp:

$$
LS=0.45S+0.45D_s+0.10E
$$

Trọng số:

| Thành phần | Trọng số |
|---|---:|
| Spread score | 45% |
| Depth score | 45% |
| Slippage score | 10% |

OBI không phải thành phần trực tiếp của điểm tổng hợp.

Module đang sử dụng:

`src/finance/liquidity_score_v2.py`

Module phiên bản trước:

`src/finance/liquidity_score.py`

### 6.10. Nhãn thanh khoản nội bộ

| liquidity_label | Khoảng điểm |
|---|---|
| VERY_HIGH | Từ 80 đến 100 |
| HIGH | Từ 60 đến dưới 80 |
| MODERATE | Từ 40 đến dưới 60 |
| LOW | Từ 20 đến dưới 40 |
| VERY_LOW | Dưới 20 |

Dashboard sử dụng cách phân nhóm đơn giản hơn:

| Nhóm hiển thị | Khoảng điểm |
|---|---|
| Thanh khoản cao | Từ 70 đến 100 |
| Thanh khoản trung bình | Từ 40 đến dưới 70 |
| Thanh khoản thấp | Dưới 40 |

Hai hệ thống phân loại cần được phân biệt khi phân tích kết quả.

### 6.11. Trạng thái điểm thanh khoản

| liquidity_is_valid | Ý nghĩa |
|---|---|
| 1 | Điểm đáp ứng điều kiện tính toán |
| 0 | Điểm không hợp lệ hoặc bị vô hiệu hóa |
| NULL | Chưa xác định |

Trạng thái hợp lệ của điểm không chứng minh rằng mô hình đã được kiểm định đầy đủ hoặc có khả năng dự báo chính xác.

---

## 7. Bảng ssi_quote_events

Bảng lưu lịch sử sự kiện quote SSI theo cơ chế append-only.

| Tên biến | Kiểu | Mô tả |
|---|---|---|
| event_id | INTEGER | Khóa chính tự tăng |
| symbol | TEXT | Mã cổ phiếu |
| timestamp | TEXT | Thời điểm snapshot |
| pipeline_received_at | TEXT | Thời điểm pipeline tiếp nhận |
| snapshot_id | INTEGER | Khóa ngoại tham chiếu snapshot |
| snapshot_json | TEXT | Snapshot được lưu dạng JSON |
| metrics_json | TEXT | Chỉ tiêu tài chính dạng JSON |
| created_at | TEXT | Thời điểm ghi vào SQLite |

### 7.1. Mục đích

- Lưu lịch sử sự kiện.
- Hỗ trợ truy vết dữ liệu.
- Hỗ trợ kiểm tra thay đổi sổ lệnh.
- Hỗ trợ nghiên cứu dữ liệu tần suất cao.

### 7.2. Phân biệt snapshot và event

market_snapshots lưu một trạng thái theo khóa duy nhất gồm symbol, timestamp và data_source.

ssi_quote_events lưu lịch sử các sự kiện được pipeline ghi nhận.

Nhiều sự kiện có thể tham chiếu đến cùng một snapshot_id.

Do đó, số lượng sự kiện không nhất thiết bằng số lượng snapshot.

Việc phát lại dữ liệu cần được kiểm soát để tránh tính trùng sự kiện trong nghiên cứu.

---

## 8. Bảng anomaly_baselines

Bảng hỗ trợ lưu tham chiếu thống kê.

| Tên biến | Kiểu | Ý nghĩa |
|---|---|---|
| baseline_id | INTEGER | Khóa chính |
| symbol | TEXT | Mã cổ phiếu |
| time_bucket | TEXT | Khung thời gian |
| metric | TEXT | Tên chỉ tiêu |
| baseline_mean | REAL | Giá trị trung bình tham chiếu |
| baseline_std | REAL | Độ lệch chuẩn tham chiếu |
| baseline_count | INTEGER | Số quan sát |
| trading_days | INTEGER | Số phiên giao dịch |
| updated_at | TEXT | Thời điểm cập nhật |

Khóa duy nhất:

`UNIQUE(symbol, time_bucket, metric)`

Bảng này thuộc cấu trúc hỗ trợ phát hiện bất thường.

Phương pháp tham chiếu trung vị trên dashboard hiện tại cần được phân biệt với phương pháp thống kê được thiết kế cho bảng anomaly_baselines.

---

## 9. Bảng liquidity_alerts

Bảng hỗ trợ lưu thông tin cảnh báo.

| Tên biến | Kiểu | Ý nghĩa |
|---|---|---|
| alert_id | INTEGER | Khóa chính |
| symbol | TEXT | Mã cổ phiếu |
| timestamp | TEXT | Thời điểm cảnh báo |
| rule | TEXT | Quy tắc cảnh báo |
| severity | TEXT | Mức độ cảnh báo |
| metric | TEXT | Chỉ tiêu liên quan |
| value | REAL | Giá trị quan sát |
| threshold | REAL | Ngưỡng tham chiếu |
| title | TEXT | Tiêu đề cảnh báo |
| message | TEXT | Nội dung cảnh báo |
| alert_key | TEXT | Khóa nhận diện cảnh báo |
| data_source | TEXT | Nguồn dữ liệu |
| created_at | TEXT | Thời điểm lưu cảnh báo |

Mức độ cảnh báo được hỗ trợ:

- INFO
- WARNING
- CRITICAL

Đây là cấu trúc lưu trữ hỗ trợ mở rộng, không phải bằng chứng cho thấy toàn bộ cơ chế cảnh báo đã vận hành trong phiên bản SSI hiện tại.

---

## 10. Bảng database_metadata

| Tên biến | Kiểu | Ý nghĩa |
|---|---|---|
| key | TEXT | Khóa định danh metadata |
| value | TEXT | Giá trị metadata |

Bảng hỗ trợ quản lý thông tin cơ sở dữ liệu, bao gồm phiên bản schema.

Phiên bản schema hiện tại:

`schema_version = 1`

---

## 11. Quy trình chuẩn hóa dữ liệu

### 11.1. Các trường bắt buộc

Pipeline SSI yêu cầu:

- symbol
- timestamp
- bid1, bid2, bid3
- ask1, ask2, ask3
- bid_volume1, bid_volume2, bid_volume3
- ask_volume1, ask_volume2, ask_volume3

Tổng cộng 14 trường bắt buộc.

### 11.2. Chuẩn hóa giá

$$
Price_{normalized}=Price_{source}\times Multiplier
$$

Biến cấu hình:

`SSI_PRICE_MULTIPLIER`

Giá trị mặc định:

`1`

Không thay đổi hệ số nhân nếu chưa xác nhận đơn vị giá nguồn.

### 11.3. Chuẩn hóa thời gian

Dữ liệu được chuẩn hóa để phục vụ lưu trữ và phân tích theo múi giờ Việt Nam.

Cần phân biệt:

| Trường | Ý nghĩa |
|---|---|
| timestamp | Thời điểm snapshot |
| pipeline_received_at | Thời điểm pipeline tiếp nhận |
| collected_at | Thời điểm ghi nhận snapshot |
| calculated_at | Thời điểm ghi nhận chỉ tiêu |
| created_at | Thời điểm tạo bản ghi |

Không sử dụng thời điểm ghi vào SQLite như một đại diện chắc chắn cho thời điểm phát sinh sự kiện thị trường.

Timestamp thiếu hoặc sai định dạng cần được kiểm tra thêm do bộ chuẩn hóa có cơ chế sử dụng thời gian hiện tại thay thế trong một số trường hợp.

---

## 12. Kiểm soát chất lượng dữ liệu

| Quy tắc | Điều kiện |
|---|---|
| Mã cổ phiếu | Có giá trị hợp lệ |
| Giá | Hữu hạn và dương |
| Khối lượng | Số nguyên không âm |
| Thứ tự giá mua | bid1 > bid2 > bid3 |
| Thứ tự giá bán | ask1 < ask2 < ask3 |
| Sổ lệnh chéo | bid1 không vượt ask1 |
| Độ sâu tổng | Lớn hơn 0 |
| Trường bắt buộc | Không thiếu |
| OBI | Trong khoảng [-1, 1] |
| Fill ratio | Trong khoảng [0, 1] |
| Liquidity score | Trong khoảng [0, 100] |
| Weight coverage | Trong khoảng [0, 1] |

Các snapshot không đáp ứng điều kiện của pipeline sẽ bị bỏ qua.

Thông tin sự kiện bị từ chối được ghi nhận tại:

`data/ssi_rejected_quotes.jsonl`

### 12.1. Cấu trúc nhật ký từ chối

| Tên trường | Ý nghĩa |
|---|---|
| recorded_at | Thời điểm ghi log |
| reason | Nguyên nhân từ chối |
| symbol | Mã cổ phiếu |
| field_keys | Danh sách trường nhận được |
| missing_fields | Danh sách trường bị thiếu |

Nhật ký này phục vụ kiểm tra chất lượng dữ liệu và chẩn đoán lỗi.

---

## 13. Tổng hợp dữ liệu nghiên cứu

### 13.1. Tổng hợp theo phút

Trong nghiên cứu kiểm định mô hình, dữ liệu được tổng hợp theo mã cổ phiếu và từng phút giao dịch.

Snapshot cuối cùng trong mỗi nhóm mã-phút được sử dụng theo thiết kế kiểm định.

### 13.2. Tổng hợp theo 5 phút

Dashboard sử dụng khung thời gian 5 phút để xây dựng tham chiếu lịch sử.

Phương pháp tổng hợp sử dụng trung vị nhằm hạn chế ảnh hưởng của quan sát cực đoan.

### 13.3. Khung thời gian nghiên cứu

| Phiên | Khoảng thời gian |
|---|---|
| Buổi sáng | 09:00 đến trước 11:30 |
| Buổi chiều | 13:00 đến trước 14:45 |

Tổng số phút theo lưới nghiên cứu:

`255 phút/phiên`

Đây là quy ước lưới thời gian phục vụ kiểm định, không phải mô tả đầy đủ tất cả các giai đoạn giao dịch của HOSE.

### 13.4. Độ phủ dữ liệu

$$
Coverage=
\frac{N_{observed}}{N_{expected}}\times100
$$

Trong đó:

- Nobserved: Số quan sát mã-phút hợp lệ.
- Nexpected: Số quan sát mã-phút kỳ vọng.

Với 30 cổ phiếu:

$$
N_{expected}=30\times255=7650
$$

Độ phủ được sử dụng để đánh giá mức độ đầy đủ của dữ liệu trước khi nghiên cứu.

---

## 14. Nguồn gốc và luồng dữ liệu

| Nhóm dữ liệu | Module phụ trách |
|---|---|
| Xác thực SSI | src/ssi_api/auth.py |
| REST API | src/ssi_api/client.py |
| WebSocket | src/ssi_api/websocket.py |
| Chuẩn hóa sự kiện | src/ssi_api/normalizer.py |
| Chuẩn hóa snapshot | src/data/collector.py |
| Điều phối pipeline | ssi_pipeline.py |
| Chênh lệch giá | src/finance/spread.py |
| OBI | src/finance/obi.py |
| Độ sâu | src/finance/depth.py |
| Dòng vốn nước ngoài | src/finance/foreign_flow.py |
| Trượt giá | src/finance/slippage.py |
| Điểm thanh khoản V2 | src/finance/liquidity_score_v2.py |
| Cơ sở dữ liệu | src/data/database.py |
| Lưu trữ và truy xuất | src/data/repository.py |
| Kiểm định | model_validation.py |
| Trực quan hóa | app.py |

---

## 15. Giới hạn sử dụng dữ liệu

- Chỉ quan sát ba mức giá mua và bán.
- Không phản ánh toàn bộ thanh khoản thị trường.
- Khối lượng chờ không đồng nghĩa với khối lượng khớp lệnh.
- OBI không đồng nghĩa với dòng tiền giao dịch thực tế.
- Trượt giá được tính bằng mô phỏng tĩnh.
- Không xét phí giao dịch, thuế và độ trễ thực hiện.
- Dữ liệu thiếu không được tự động nội suy.
- Đơn vị dữ liệu nguồn cần được xác nhận đầy đủ.
- Kết quả tính điểm không phải khuyến nghị đầu tư.
- Các tham số mô hình chưa được chứng minh là tối ưu.

---

## 16. Bảo mật và quản trị dữ liệu

- Không lưu thông tin xác thực API trong từ điển dữ liệu.
- Không công khai API Key, Secret Key hoặc Access Token.
- Không chia sẻ file .env thật.
- Không thay đổi dữ liệu lịch sử nhằm cải thiện kết quả nghiên cứu.
- Phân biệt dữ liệu thực tế và dữ liệu mô phỏng.
- Kiểm soát quyền chia sẻ dữ liệu thị trường.
- Sao lưu dữ liệu trước khi thực hiện bảo trì.
- Cập nhật từ điển dữ liệu khi schema hoặc phương pháp tính thay đổi.

---

## 17. Tài liệu kỹ thuật tham chiếu

- SSI FastConnect API: https://developers.ssi.com.vn/
- SQLite Data Types: https://www.sqlite.org/datatype3.html
- SQLite Documentation: https://www.sqlite.org/docs.html
- Python Documentation: https://docs.python.org/3/
- Pandas Documentation: https://pandas.pydata.org/docs/

Mã nguồn tham chiếu trực tiếp:

- src/data/database.py
- src/data/repository.py
- ssi_pipeline.py
- src/finance/
- model_validation.py

---

**VN30 LIQUIDITY RADAR**

*Data Governance · Financial Analytics · Reproducible Research*
