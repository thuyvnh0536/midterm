# Agent Track của Nhóm 10

Agent Track tổ chức bốn giai đoạn của bài thành các agent chuyên môn. Nhánh này dùng 5 bộ giá đóng cửa FiinProX và 7 output trong bài Nhóm 10. Danh sách trong cột `Index/Sector` gồm `Banks L1`, `Technology L1`, `Consumer Goods L1`, `Real Estate L2` và `Steel L4`. Phân tích rủi ro cho từng ngành, ở VaR và ES một phiên mức 95% và 99%. Cửa sổ 1.000 phiên, lịch ước lượng lại mỗi 20 phiên và cách chia mẫu theo thời gian theo thiết kế bài chính.

## Chạy từ thư mục chính

Giải nén cả ZIP rồi mở Terminal hoặc PowerShell ngay tại thư mục chứa `midterm_template.ipynb`. Dùng Python 3.12 và cài thư viện trước lần chạy đầu tiên.

```bash
python -m pip install -r requirements.txt
python agent_track/multi_agent_risk.py
```

Planner mặc định chạy offline. Để tái hiện kịch bản có phản biện trong bản nộp, chạy:

```bash
python agent_track/multi_agent_risk.py --inject-normal
```

Cờ `--inject-normal` cố ý đổi lựa chọn ban đầu sang phân phối chuẩn cho phần phân tích ứng viên, để CriticAgent phát hiện mâu thuẫn với EDA và yêu cầu sửa. Lần sửa dùng Student-t theo bằng chứng của tập huấn luyện, chọn lại ứng viên và tính lại kết quả hạ nguồn. Bộ backtest đối chiếu của bài vẫn dùng đủ các mô hình, kể cả các benchmark phân phối chuẩn. Đây là kịch bản kiểm thử Lab 8, có cờ riêng để nhận biết trong audit trail.

| File trong `agent_track/run/` | Cách dùng |
|---|---|
| `trace.jsonl` | Mỗi dòng là một sự kiện, gồm việc gọi tool, ghi blackboard kèm hash, phản biện, chạy lại và quyết định duyệt. |
| `results.json` | Dữ liệu được trích từ blackboard. Đọc các cấu hình, nguồn kết quả và các kiểm tra của critic cạnh bảng số. |
| `report_draft.md` | Bản nháp tạo bằng code từ kết quả blackboard, để nhóm kiểm tra. |
| `report_final.md` | Chỉ xuất hiện sau khi người dùng chủ động duyệt một bản nháp đã qua kiểm tra bắt buộc. |

## Kiểm tra kết quả và duyệt

Bản demo ở thư mục chính dùng bộ kết quả từ lần chạy scripted đi kèm ZIP. Cửa sổ `LIVE_DEMO.html` hoạt động offline và có thể mở trong lúc chạy lại bằng Terminal. Các bảng của bài chính nằm trong `outputs_sector_volatility/`. Sau khi chạy lại
kịch bản có phản biện, có thể cập nhật nội dung HTML bằng:

```bash
python agent_track/build_live_demo.py
```

Chế độ mặc định kiểm tra nguồn xác định trước và dựng lại lợi suất từ Excel. Các kết quả ước lượng tốn thời gian được nạp từ output đã xác minh của bài chính. Tool rủi ro dùng lại các dự báo phương sai nhân quả để tính VaR, ES và backtest tại phiên chạy. Nếu cần ước lượng lại các mô hình từ đầu, dùng thư mục riêng để đối chiếu:

```bash
python agent_track/multi_agent_risk.py --recompute --inject-normal --run-dir agent_track/run_recomputed
```

Phần ước lượng lại dùng các hàm trong bài chính và cần thêm thời gian. Lệnh `python run_analysis.py` chạy toàn bộ phân tích gốc, gồm cả các kiểm định bootstrap của Output 7.

Sau khi mở và đối chiếu `report_draft.md`, người trong nhóm có thể duyệt hoặc từ chối trực tiếp trên thư mục kết quả đó:

```bash
python agent_track/multi_agent_risk.py --review approve
python agent_track/multi_agent_risk.py --review reject
```

Thêm `--run-dir` nếu đang duyệt một lần chạy ở thư mục khác. Bản chạy kèm ZIP ở trạng thái chờ nhóm duyệt.

## Planner LLM và cách đối chiếu

Chế độ này đọc các biến môi trường `LLM_BASE_URL`, `LLM_MODEL` và `LLM_API_KEY` khi dùng nhà cung cấp yêu cầu key. Dùng URL gốc tương thích Chat Completions và tên model mà tài khoản của bạn có quyền dùng. Có thể dùng Ollama phục vụ cục bộ qua `http://localhost:11434/v1`. Giữ API key ở biến môi trường trên máy cá nhân. Khi chạy chế độ LLM, endpoint bạn cấu hình nhận tên bước, tên mục trên blackboard và các đối số được phép.

```bash
python agent_track/multi_agent_risk.py --planner scripted --inject-normal --run-dir agent_track/run_scripted
python agent_track/multi_agent_risk.py --planner llm --inject-normal --run-dir agent_track/run_llm
python agent_track/planners.py agent_track/run_scripted agent_track/run_llm
```

Tập dữ liệu, lịch kiểm thử và kịch bản phản biện nên giống nhau ở hai lần chạy. LLM nhận trạng thái điều phối và đề xuất bước tiếp theo trong tập cho phép. Python kiểm tra cấu trúc phản hồi, agent, điều kiện phụ thuộc và đối số. Nếu thiếu cấu hình, kết nối lỗi hoặc quyết định sai, orchestrator dùng planner cố định và ghi nguyên nhân vào trace. Công cụ so sánh hiển thị số quyết định được chấp nhận, số lần fallback và sự trùng khớp của kết quả. Khi thiếu cấu hình, bài kiểm tra ghi 7 lần fallback và cho cùng kết quả định lượng với planner cố định. Một endpoint mô phỏng cục bộ trả 5 quyết định hợp lệ và 2 quyết định bị từ chối. Lần chạy đó đổi thứ tự RiskAgent và DependenceAgent, nhưng cả 10 phần dữ liệu dùng trong phép so sánh vẫn trùng khớp. Đây là kiểm thử điều phối và đường lui. Khi nhóm chạy với nhà cung cấp LLM thật, ghi nhà cung cấp, model, ngày chạy và vai trò điều phối vào Phụ lục B.

## Vai trò và phạm vi

| Agent | Quyền và trách nhiệm |
|---|---|
| DataAgent | Dựng lại giá/lợi suất từ 5 file Excel của đề tài và kiểm tra nguồn. |
| EDAAgent | Đọc đặc điểm dữ liệu và đưa ra lý do cân nhắc Student-t và họ GARCH. |
| ModelAgent | Xét các ứng viên phù hợp, dùng BIC trong tập huấn luyện và kiểm tra điều kiện ước lượng. |
| DependenceAgent | Gọi phân tích liên ngành VAR và CCC/DCC theo bài chính. |
| RiskAgent | Dự báo rủi ro một phiên và tính các kiểm định backtest. |
| CriticAgent | Đọc kết quả để kiểm tra dữ liệu, thứ tự thời gian, lựa chọn mô hình và kết quả backtest. |
| ReporterAgent | Tạo bản nháp từ số đã ghi. Quyết định duyệt do người dùng thực hiện. |

Xem `APPENDIX_C.docx` để đưa sơ đồ kiến trúc, ví dụ phản biện, giới hạn và chi phí vào báo cáo. Xem `LIVE_DEMO.html` ở thư mục chính để trình bày trong hai phút.
