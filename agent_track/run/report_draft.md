# Bản nháp Agent Track · Nhóm 10

Bản nháp cho nhóm đối chiếu. Mọi số liệu bên dưới được lấy từ blackboard.
Xem dữ liệu máy đọc trong `results.json` và dấu vết trong `trace.jsonl`.

## Nguồn và thiết kế ngoài mẫu

Các ngành FiinProX gồm Banks L1, Technology L1, Consumer Goods L1, Real Estate L2, Steel L4.
2,966 phiên lợi suất đồng bộ từ 2015-01-06 đến 2026-11-20. Chia theo thời gian thành 2,224 phiên huấn luyện và 742 phiên kiểm tra. Tập huấn luyện kết thúc 2023-11-27. Dự báo đầu tiên là 2023-11-28.
Cửa sổ 1,000 phiên, ước lượng lại mỗi 20 phiên. VaR và ES một phiên ở mức 99% và 95%.
Nguồn ước lượng và dự báo phương sai: verified Group 10 rolling fits; live VaR/ES.

## EDA và lựa chọn trên huấn luyện

| Ngành | JB p | ARCH-LM p | Độ nhọn vượt chuẩn | Phân phối gợi ý | ARMA | Chọn theo BIC | BIC | Độ dai dẳng |
|---|---:|---:|---:|---|---|---|---:|---:|
| Banks L1 | 7.36e-198 | 1.29e-45 | 3.014 | t | ARMA(0,0) | EGARCH-t | 7816.82 | 0.9643 |
| Technology L1 | 0 | 1.59e-36 | 4.067 | t | ARMA(0,0) | GJR-t | 7187.42 | 0.9662 |
| Consumer Goods L1 | 0 | 9.8e-36 | 3.995 | t | ARMA(1,0) | EGARCH-t | 5800.89 | 0.9206 |
| Real Estate L2 | 6.05e-242 | 5.47e-56 | 3.370 | t | ARMA(1,0) | EGARCH-t | 6931.66 | 0.9368 |
| Steel L4 | 3.99e-56 | 6.09e-47 | 1.651 | t | ARMA(0,1) | GJR-t | 8766.05 | 0.9710 |

## Tương tác liên ngành

Phân tích VAR(1) có bán kính phổ 0.087. DCC cộng tham số tương quan được 0.9784 và tăng log-likelihood so với CCC 169.75 điểm. Các thống kê mô tả mức liên hệ và khả năng dự báo giữa ngành.

## VaR, ES và backtest ứng viên đã chọn

| Ngành | Mô hình | Mức | VaR TB (%) | ES TB (%) | Số lần vượt | Kỳ vọng | UC p | IND p | CC p | Tổn thất phân vị | FZ0 | Basel |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Banks L1 | EGARCH-t | 99% | 3.22 | 4.50 | 7 | 7.42 | 0.876 | 0.715 | 0.924 | 0.0548 | 1.7321 | Green |
| Banks L1 | EGARCH-t | 95% | 1.81 | 2.74 | 33 | 37.10 | 0.482 | 0.241 | 0.393 | 0.1477 | 1.0376 | — |
| Technology L1 | GJR-t | 99% | 4.65 | 6.77 | 6 | 7.42 | 0.588 | 0.754 | 0.822 | 0.0565 | 1.7615 | Green |
| Technology L1 | GJR-t | 95% | 2.51 | 3.95 | 41 | 37.10 | 0.518 | 0.028 | 0.073 | 0.1815 | 1.2879 | — |
| Consumer Goods L1 | EGARCH-t | 99% | 2.25 | 3.02 | 6 | 7.42 | 0.588 | 0.754 | 0.822 | 0.0375 | 1.3079 | Green |
| Consumer Goods L1 | EGARCH-t | 95% | 1.32 | 1.93 | 31 | 37.10 | 0.291 | 0.548 | 0.478 | 0.1015 | 0.6435 | — |
| Real Estate L2 | EGARCH-t | 99% | 4.28 | 5.72 | 7 | 7.42 | 0.876 | 0.715 | 0.924 | 0.0585 | 1.7488 | Green |
| Real Estate L2 | EGARCH-t | 95% | 2.52 | 3.66 | 35 | 37.10 | 0.721 | 0.567 | 0.797 | 0.1898 | 1.2422 | — |
| Steel L4 | GJR-t | 99% | 4.35 | 5.81 | 7 | 7.42 | 0.876 | 0.715 | 0.924 | 0.0618 | 1.8429 | Green |
| Steel L4 | GJR-t | 95% | 2.58 | 3.73 | 21 | 37.10 | 0.003 | 0.621 | 0.012 | 0.1767 | 1.2458 | — |

Bảng này hiển thị ứng viên đã chọn từ tập huấn luyện. Đọc tất cả phương pháp và hai mức tin cậy trong `backtests` của `results.json`. Basel chỉ tính cho VaR 99% trên 250 phiên cuối. Các kiểm định và điểm mất mát đánh giá dự báo ngoài mẫu.

## Phản biện và sửa đổi

Vòng sửa 1 dùng lại khuyến nghị từ EDA, chọn ứng viên rồi chạy lại VaR/ES và backtest.
- Banks L1: GARCH-n → EGARCH-t.
- Technology L1: GARCH-n → GJR-t.
- Consumer Goods L1: GARCH-n → EGARCH-t.
- Real Estate L2: GARCH-n → EGARCH-t.
- Steel L4: GARCH-n → GJR-t.

| Kiểm tra | Trạng thái | Nội dung |
|---|---|---|
| `sample` | Đạt | Đối chiếu đủ năm ngành, số phiên, lịch đồng bộ và cửa sổ ước lượng. |
| `coverage_grid` | Đạt | Cùng tập ngoài mẫu cho mọi ngành, mô hình và mức tin cậy. Kiểm tra ES, VaR và cờ vượt ngưỡng. |
| `no_lookahead` | Đạt | Dự báo có thông tin đến đúng phiên trước. Lịch refit, cửa sổ và lỗ quan sát khớp dữ liệu gốc. |
| `selected_fit` | Đạt | Mô hình được chọn có ước lượng hợp lệ và cú sốc phương sai giảm dần. |
| `tail_distribution` | Đạt | Phân phối sai số của mô hình được chọn phù hợp tín hiệu đuôi dày trên tập huấn luyện. |
| `selected_forecasts` | Đạt | Ứng viên được chọn khớp nhãn trong bảng dự báo và backtest. |
| `basel_zone` | Đạt | Kiểm tra vùng đỏ Basel của mô hình được chọn ở 99%. |
| `backtest_minimum` | Cảnh báo | Kiểm tra có ít nhất một phương pháp vượt qua kiểm định Kupiec UC theo ngành và mức tin cậy. Giữ cảnh báo thực nghiệm để tránh chọn lại mô hình theo tập kiểm tra. Mục liên quan gồm Steel L4 · 95%. |

Giữ nguyên các cảnh báo backtest trong báo cáo. Thu thập thêm dữ liệu và thử thiết kế mới trên một mẫu độc lập nếu cần đánh giá lại nhóm kết quả bị bác bỏ.
