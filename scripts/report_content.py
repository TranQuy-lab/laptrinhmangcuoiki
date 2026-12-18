# -*- coding: utf-8 -*-
"""Nội dung báo cáo đồ án Lập trình mạng — NetPivot: Network Pivoting qua đường hầm HTTP/HTTPS."""

TITLE = "NGHIÊN CỨU VÀ MÔ PHỎNG KỸ THUẬT NETWORK PIVOTING QUA ĐƯỜNG HẦM HTTP/HTTPS TRONG KỊCH BẢN DI CHUYỂN NGANG"
SUBTITLE = "Đồ án môn Lập trình mạng — nguyên mẫu NetPivot: C2 long-poll đa pivot, HTTP proxy và tunnel TCP nhiều luồng qua CONNECT"
SHORT_TITLE = "NetPivot — Network Pivoting qua đường hầm HTTP/HTTPS"
REPO_URL = "https://github.com/TranQuy-lab/laptrinhmangcuoiki"
DATE_TEXT = "Thành phố Hồ Chí Minh, tháng 12 năm 2026"

BLOCKS = [
    # ------------------------------------------------------------------ TÓM TẮT
    ("h1", "TÓM TẮT"),
    ("p", "Trong mạng doanh nghiệp hiện đại, phần lớn máy trạm và máy chủ nội bộ nằm sau NAT hoặc tường lửa, không có địa chỉ IP công khai và không nhận được kết nối TCP khởi tạo từ bên ngoài. Bài toán đặt ra cho đồ án là: làm thế nào để một máy điều khiển bên ngoài vẫn sử dụng được đường ra Internet của một máy nằm bên trong, đồng thời mở được các kết nối TCP tới những dịch vụ đích mà nó không có route trực tiếp — nói cách khác là thực hiện **network pivoting** và **lateral movement** qua một đường hầm HTTP/HTTPS. Đồ án nghiên cứu cơ chế NAT/PAT, HTTP proxy (absolute-URI và `CONNECT`), mô hình command-and-control (C2) dạng long-poll, kỹ thuật đóng khung (framing) và ghép nhiều luồng TCP (multiplexing) trên một kênh truyền duy nhất."),
    ("p", "Sản phẩm là nguyên mẫu **NetPivot** viết bằng Python thuần: `tunnel/server.py` (576 dòng) cung cấp hai listener C2 HTTP/HTTPS, một HTTP proxy cổng 8081 hỗ trợ cả absolute-URI lẫn `CONNECT`, bảng định tuyến CIDR dài nhất tới nhiều pivot; `tunnel/agent.py` (391 dòng) chạy trên pivot host, không mở cổng lắng nghe nào, chủ động gọi ra C2 bằng HTTPS có xác thực token và certificate pin SHA-256, mở socket tới đích và chuyển byte thô cho tunnel `CONNECT`. Hệ thống được kiểm chứng trong lab Docker ba phân đoạn tách biệt (edge, DMZ, Core) với hai pivot, ba dịch vụ đích và bốn kịch bản từ chối. Kết quả đo ngày 18/12/2026: tải tệp 2 MiB qua `CONNECT` + TLS tới portal (pivot2) đạt trung vị **15,25 MB/s** trong 0,138 s; bốn tunnel song song đạt **31,19 MB/s** tổng; request HTTP nhỏ qua absolute-URI (pivot1) có trung vị **26,31 ms** so với **0,38 ms** khi đi trực tiếp; đặt thêm 20 ms và 80 ms RTT bằng `tc netem` làm thông lượng giảm còn 9,7 MB/s và 3,6 MB/s. Một thí nghiệm tối ưu nhịp long-poll cho thấy độ trễ giảm từ 1.129 ms xuống 26 ms khi C2 trả lời ngay lúc có dữ liệu (`ACTIVE_HOLD=0,02`). Token sai bị C2 trả 404 và agent dừng; certificate pin sai bị từ chối ngay ở bắt tay TLS. Từ `att` chỉ thấy mạng edge, mọi kết nối tới DMZ/Core đều `Network unreachable` — chứng minh đường ra duy nhất là tunnel."),
    ("p", "**Từ khoá:** network pivoting, lateral movement, HTTP tunnel, HTTPS CONNECT, C2 long-poll, TCP multiplexing, certificate pinning, NAT traversal, Lập trình mạng."),

    # ------------------------------------------------------------------ ABBREVIATIONS
    ("h1", "DANH MỤC TỪ VIẾT TẮT"),
    ("table", {
        "caption": "Bảng 0.1. Các từ viết tắt dùng trong báo cáo",
        "headers": ["Từ viết tắt", "Nguyên nghĩa / Giải thích"],
        "widths": [3.2, 12.3],
        "rows": [
            ["C2", "Command and Control — kênh điều khiển pivot"],
            ["NAT / PAT", "Network Address Translation / Port Address Translation"],
            ["TCP / TLS", "Transmission Control Protocol / Transport Layer Security"],
            ["CONNECT", "Phương thức HTTP proxy để mở một tunnel TCP trong suốt"],
            ["CIDR", "Classless Inter-Domain Routing — ký hiệu mạng dạng a.b.c.d/len"],
            ["CID", "Connection Identifier — định danh luồng trong kênh C2"],
            ["ALPN / SNI", "Application-Layer Protocol Negotiation / Server Name Indication"],
            ["CA / pin", "Certificate Authority / ghim giá trị băm chứng chỉ máy chủ"],
            ["RTT", "Round-Trip Time — thời gian một vòng khứ hồi mạng"],
            ["MTU", "Maximum Transmission Unit"],
            ["HTTP/1.1", "Phiên bản giao thức HTTP chạy trên TCP (RFC 9110/9112)"],
            ["Base64", "Biểu diễn nhị phân bằng ký tự ASCII (RFC 4648)"],
            ["Lab", "Phòng thí nghiệm mô phỏng, mạng cô lập do người học dựng"],
        ],
    }),
    ("pagebreak", None),

    # ------------------------------------------------------------------ TOC
    ("toc", None),
    ("pagebreak", None),
    ("lof", None),
    ("pagebreak", None),

    # ------------------------------------------------------------------ MỞ ĐẦU
    ("h1", "MỞ ĐẦU"),
    ("h2", "Bối cảnh và lý do chọn đề tài"),
    ("p", "Một máy tính trong mạng LAN thường chỉ có địa chỉ riêng như `192.168.1.15` hoặc `10.0.0.5`. Khi máy đó truy cập Internet, router biên thực hiện NAT/PAT: thay địa chỉ nguồn bằng địa chỉ công cộng và ghi lại ánh xạ cổng trong một bảng tạm thời. Nhờ bảng đó, gói tin trả về mới được chuyển đúng về máy gốc. Tuy nhiên, nếu một máy bên ngoài chủ động gửi kết nối vào địa chỉ riêng của máy đó thì gói tin không có mục tương ứng trong bảng NAT và bị loại bỏ. Đây là lý do vì sao các dịch vụ nội bộ như web nội bộ, SSH, cơ sở dữ liệu hay dashboard quản trị không thể truy cập trực tiếp từ xa nếu thiếu port-forward hoặc VPN."),
    ("p", "Kỹ thuật **network pivoting** giải quyết mâu thuẫn này bằng cách biến một máy nằm sau NAT thành điểm trung chuyển: máy đó chủ động mở kết nối ra ngoài tới một server điều khiển, rồi dùng kết nối đã mở để nhận lệnh và chuyển tiếp dữ liệu tới các tài nguyên trong mạng nội bộ. Khi kết hợp với **lateral movement** — di chuyển ngang qua nhiều máy trong cùng mạng — pivot host trở thành bàn đạp để quan sát, truy cập và kiểm chứng luồng dữ liệu giữa các phân đoạn. Trong phạm vi môn Lập trình mạng, đề tài này chạm tới gần như toàn bộ các khối kiến thức cốt lõi: socket TCP/UDP, mô hình client–server, HTTP, proxy, TLS, lập trình đa luồng, xử lý đồng thời và ảnh hưởng của NAT cùng địa chỉ IP tới thiết kế giao thức."),
    ("p", "Điểm khiến đề tài thú vị về mặt kỹ thuật là sự xuất hiện của **TCP bên trong HTTP**: một giao thức vốn chạy trên TCP lại được dùng làm vật chứa cho nhiều kết nối TCP khác. Khi `curl` mở một kết nối HTTPS qua proxy, nó gửi `CONNECT` rồi để TLS tự bắt tay xuyên suốt tới server đích; proxy và agent chỉ chuyển byte mà không thể đọc nội dung. Đồng thời, vì kênh điều khiển chỉ là các request HTTP theo nhịp poll, nhiều luồng TCP đồng thời phải được đóng gói thành từng frame và ghép lại theo `cid` (connection id). Những chi tiết tưởng như nhỏ — chọn `ACTIVE_HOLD` 20 ms thay vì để long-poll ngủ đủ 1 s, đặt `TCP_NODELAY` trên socket proxy, hay trả response ngay khi agent vừa có dữ liệu gửi lên — quyết định hệ thống có dùng được hay không. Đó là những “thứ thú vị” mà báo cáo muốn mổ xẻ bằng số đo thực nghiệm."),

    ("h2", "Mục tiêu của đồ án"),
    ("bullet", [
        "Làm rõ cơ chế NAT/PAT, lý do phía sau NAT phải là bên khởi tạo kết nối, và mối quan hệ giữa proxy, tunnel, reverse tunnel, C2 polling trong bài toán lateral movement.",
        "Phân tích ngữ nghĩa HTTP proxy: request dạng absolute-URI cho `http://`, phương thức `CONNECT` cho `https://` hoặc TCP bất kỳ, và vì sao TLS vẫn được bảo toàn đầu-cuối.",
        "Thiết kế và cài đặt nguyên mẫu **NetPivot** bằng Python thuần, gồm C2 long-poll đa pivot, HTTP proxy, tunnel TCP nhiều luồng đóng khung bằng JSON + base64, định tuyến CIDR theo longest-prefix, và cơ chế thực thi lệnh `/exec`.",
        "Mô phỏng trong lab Docker ba phân đoạn (edge — DMZ — Core): kiểm chứng kịch bản pivoting một tầng và hai tầng, cách ly route, token sai, certificate pin sai; đo thông lượng, độ trễ, ảnh hưởng RTT và hiệu quả tối ưu nhịp poll.",
        "Phân tích đánh đổi thiết kế (JSON + base64 so với khung nhị phân, head-of-line blocking, giới hạn kích thước frame) và đề xuất hướng nâng cấp lên WebSocket/TLS.",
    ]),

    ("h2", "Phạm vi, phương pháp và đóng góp"),
    ("p", "Toàn bộ thực nghiệm được thực hiện trong môi trường lab do người học tự dựng: các tiến trình `server.py`, `agent.py` và các dịch vụ đích chạy trong các container Docker thuộc ba mạng nội bộ tách biệt. Mã nguồn tunnel chỉ dùng thư viện chuẩn của Python 3.12; không có thư viện mạng bên thứ ba. Luồng kiểm thử dùng `curl` hoặc đoạn Python nhỏ làm client, các trang HTML tĩnh và tệp 2 MiB làm đích, và các script shell để dựng lab, đo thời gian, thu thập JSON."),
    ("p", "Phương pháp gồm bốn bước: (1) nghiên cứu tài liệu RFC 9110, RFC 9112, RFC 9293, RFC 3022, RFC 1928 và tài liệu Python; (2) dựng nguyên mẫu nhỏ cho từng thành phần — một GET qua proxy, rồi `CONNECT`, rồi vòng lặp agent và `/exec`; (3) hợp nhất thành hệ thống hoàn chỉnh với hai pivot và định tuyến CIDR, chạy kịch bản kiểm thử; (4) đo, phân tích kết quả và ghi nhận giới hạn. Đóng góp chính của đồ án gồm: một mô hình tham chiếu dễ đọc cho HTTP tunneling có nhiều pivot; bộ mã nguồn ngắn gọn, chạy trên Linux/Windows; bộ script dựng lab và số liệu đo tái lập được; và phần phân tích các đánh đổi thiết kế để làm nền cho phiên bản dùng WebSocket/TLS."),
    ("callout", ("Góc nhìn xuyên suốt", "Đồ án không xem proxy, tunnel và C2 là ba thứ rời rạc. Chúng là ba lớp của cùng một ý tưởng: **đảo chiều chiều khởi tạo kết nối**. Agent phải là bên gọi ra trước; mọi thứ còn lại — task, kết quả, frame tunnel — chỉ là payload được nhét vào những lần gọi ra đó.")),

    # ------------------------------------------------------------------ CHƯƠNG 1
    ("pagebreak", None),
    ("h1", "CHƯƠNG 1. CƠ SỞ LÝ THUYẾT VÀ BÀI TOÁN NETWORK PIVOTING"),
    ("h2", "1.1. NAT/PAT và giới hạn của kết nối đi vào"),
    ("p", "NAT (Network Address Translation) ra đời để giải quyết tình trạng cạn địa chỉ IPv4 và cho phép nhiều máy trong mạng riêng dùng chung một địa chỉ công cộng. Với PAT (Port Address Translation), router không chỉ đổi địa chỉ IP mà còn đổi số cổng nguồn, nhờ đó nhiều kết nối đồng thời từ các máy khác nhau có thể được phân biệt. RFC 3022 mô tả cơ chế này và cũng nêu rõ giới hạn: NAT chỉ chuyển được gói tin thuộc về một kết nối đã có mục trong bảng ánh xạ; kết nối mới đi từ ngoài vào địa chỉ riêng không có mục nào để tra cứu."),
    ("figure", {"path": "report_assets/fig1_nat.png", "caption": "Hình 1.1. NAT/PAT: kết nối đi ra tạo mục ánh xạ tạm thời; kết nối không hẹn đi vào bị loại bỏ"}),
    ("p", "Hãy xét một máy agent có địa chỉ `10.0.0.5`, cổng nguồn `53422`, gửi SYN tới server `203.0.113.10:443`. Router biên ghi vào bảng NAT một mục như `10.0.0.5:53422 ↔ 203.0.113.7:61001`, sau đó gửi gói tin ra ngoài với địa chỉ nguồn mới. Khi server trả lời tới `203.0.113.7:61001`, router tra bảng, đổi ngược địa chỉ đích thành `10.0.0.5:53422` và chuyển vào mạng LAN. Cơ chế này hoạt động tốt cho lưu lượng đi ra, nhưng một kết nối TCP mới do server khởi tạo tới `10.0.0.5:22` sẽ không có mục tương ứng và bị firewall/NAT loại bỏ. Ngay cả khi router có chức năng port-forward, việc mở một cổng vào mạng nội bộ cũng làm tăng bề mặt tấn công và thường bị chính sách mạng doanh nghiệp chặn."),
    ("p", "Từ ràng buộc đó hình thành nguyên tắc thiết kế cốt lõi của reverse tunnel: **phía sau NAT phải chủ động mở kết nối ra ngoài trước**. Khi kết nối đã được thiết lập và duy trì trong bảng NAT, dữ liệu hai chiều có thể đi trên kết nối đó mà không cần bất kỳ cổng vào nào. Server bên ngoài không “gọi vào” agent; thay vào đó, agent định kỳ gọi ra server và server trả lời kèm công việc cần làm. Đây chính là cơ sở của C2 long-poll và reverse HTTP tunnel — và cũng là lý do trong NetPivot agent **không mở một cổng lắng nghe nào**."),
    ("callout", ("Trực giác NAT", "Bảng NAT giống như danh sách khách đã đăng ký ra vào một toà nhà. Chỉ người đã đăng ký đi ra mới được bảo vệ quay vào; người lạ từ ngoài gõ cửa mà không có tên trong danh sách sẽ bị chặn. Agent phải tự mình “đăng ký” trước, rồi mới có thể nhận thư hồi âm.")),

    ("h2", "1.2. Network Pivoting và Lateral Movement"),
    ("p", "**Pivoting** là kỹ thuật dùng một máy đã truy cập được làm điểm trung chuyển để tới các máy hoặc dịch vụ mà máy điều khiển không với tới trực tiếp. Trong mạng phẳng truyền thống, pivot thường gặp ở dạng SSH local port forwarding (`ssh -L`) hoặc SOCKS proxy (`ssh -D`). Với HTTP/HTTPS, pivot thường được thực hiện qua một HTTP proxy nằm trên máy đã kiểm soát: trình duyệt hoặc `curl` gửi request tới proxy, proxy mở kết nối tới đích và chuyển dữ liệu ngược lại."),
    ("p", "**Lateral movement** là bước di chuyển ngang trong mạng sau khi đã có một chỗ đứng ban đầu. Trong mô hình mô phỏng của đồ án, máy điều khiển (`att`) không nằm trong mạng nội bộ; nó chỉ thấy được server trung gian C2 (`np-c2`). Pivot host (agent) mở kết nối ra server trung gian, còn máy điều khiển gửi traffic vào server đó. Như vậy về mặt logic, máy điều khiển “nhìn thấy” mạng nội bộ thông qua con mắt của pivot host: các kết nối TCP tới `172.28.20.30:80`, `172.28.40.60:443` hay bất kỳ dịch vụ nào khác đều **xuất phát từ IP của pivot host**. Đây là điểm phân biệt quan trọng giữa proxy thông thường (chạy trên máy có IP công khai) và pivot proxy (egress qua máy nạn nhân)."),
    ("p", "Khi có hai pivot nằm ở hai phân đoạn khác nhau, máy điều khiển có thể chọn đường đi bằng định tuyến theo CIDR: đích trong DMZ đi qua pivot1, đích trong Core đi qua pivot2. Cách tổ chức này mô phỏng tình huống thực tế trong đó một máy bị chiếm chỉ nhìn thấy mạng của chính nó, còn máy khác nhìn thấy mạng sâu hơn — và công cụ proxy phải biết chia luồng theo tuyến đường thay vì dồn tất cả qua một pivot."),

    ("h2", "1.3. HTTP proxy: absolute-URI và CONNECT"),
    ("p", "HTTP là giao thức request–response dạng văn bản. Khi client nói trực tiếp với origin server, request line có dạng origin-form: `GET /index.html HTTP/1.1` kèm header `Host`. Khi client nói qua một HTTP forward proxy, client chỉ định toàn bộ URL trong request line — gọi là **absolute-form** theo RFC 9112: `GET http://example.com/index.html HTTP/1.1`. Nhờ dạng này, proxy biết đích và mở kết nối tới origin server thay cho client."),
    ("p", "Với HTTPS thì khác. Proxy không thể đọc URL để biết đích, và cũng không nên đọc nội dung. Client thay vào đó mở một kết nối TCP tới proxy và gửi phương thức **`CONNECT`**: `CONNECT portal:443 HTTP/1.1` kèm `Host: portal:443`. Nếu proxy chấp nhận, nó mở kết nối TCP tới đích rồi trả `HTTP/1.1 200 Connection Established`. Từ thời điểm đó, hai socket được nối thông thô: client tự bắt tay TLS qua proxy tới server đích, proxy chỉ chuyển byte. Theo RFC 9110, `CONNECT` không mang body và biến proxy thành một ống dẫn TCP trong suốt (tunnel)."),
    ("figure", {"path": "report_assets/fig1_http_proxy.png", "caption": "Hình 1.2. HTTP proxy: absolute-URI cho HTTP (proxy đọc request); CONNECT cho HTTPS (proxy chỉ chuyển byte, TLS vẫn đầu-cuối)"}),
    ("callout", ("Vì sao CONNECT không phá vỡ TLS?", "Proxy không nắm khoá phiên TLS của hai đầu. Nó chỉ chuyển các bản ghi TLS từ socket này sang socket kia. Muốn đọc nội dung, proxy phải đứng giữa và tự ký chứng chỉ giả (TLS interception/MITM), khi đó client sẽ kiểm tra chuỗi chứng chỉ và cảnh báo nếu không tin CA của proxy. Trong NetPivot, agent không giữ vai trò giải mã TLS của người dùng; nó chỉ là ống dẫn byte, nên tính bí mật giữa máy điều khiển và đích HTTPS vẫn được giữ nguyên. Điều này đã được kiểm chứng bằng chứng chỉ lab: `att` dùng CA riêng để xác thực đúng nginx `portal` ở đầu kia của tunnel, trong khi `agent2` không hề đọc được nội dung.")),
    ("p", "Một điểm kỹ thuật đáng chú ý: HTTP/1.1 dùng kết nối bền và có thể ghép nhiều request qua cùng một kết nối TCP. Nhưng khi client gửi `CONNECT`, kết nối đó chuyển sang chế độ tunnel thô và không còn request HTTP nào đi trên nó nữa. Vì vậy NetPivot thiết kế kênh C2 như những request HTTP **rời nhau theo nhịp long-poll**, còn dữ liệu của các tunnel CONNECT được base64 hoá và chen vào body JSON của những request đó — cho phép hàng chục kết nối TCP cùng chia sẻ một kênh HTTPS tới C2."),

    ("h2", "1.4. C2 polling và kỹ thuật long-poll"),
    ("p", "C2 (Command and Control) là kênh mà agent dùng để nhận lệnh và gửi kết quả. Với mô hình polling đơn giản, agent gọi `POST /agent/poll` theo chu kỳ cố định (ví dụ 5 s); server trả về ngay danh sách task hoặc rỗng. Mô hình này đơn giản nhưng có hai nhược điểm: độ trễ nhận lệnh trung bình bằng nửa chu kỳ, và khi không có việc thì agent vẫn tạo request liên tục gây lưu lượng vô ích."),
    ("p", "Long-poll cải thiện điều đó bằng cách server **giữ request của agent lại một thời gian** (`HOLD`) cho tới khi có dữ liệu/task, hoặc tới khi hết hạn thì trả về response rỗng. Nhờ vậy agent nhận việc gần như ngay lập tức mà không phải poll dày; đổi lại, khi không có việc thì kết nối vẫn mở nhưng không có request liên tục. Cái giá của long-poll là lúc rảnh, server không có response nào đang “bay” tới agent, nên một frame mới tạo ra phải chờ tới khi request poll hiện tại được trả. NetPivot giải quyết bằng cơ chế **`Condition`**: nhờ `wake()` mỗi khi có frame/task, hoặc nhờ cơ chế gửi rx trực tiếp — xem chi tiết ở Chương 2 và tối ưu ở Chương 4."),
    ("callout", ("Điểm thú vị: hai chiều nhưng một kênh", "Agent không mở kết nối thường trực; mỗi chu kỳ là một request HTTP mới. Tuy vậy, về mặt logic, tunnel vẫn là song công vì frame đi lên nằm trong body POST (`rx`), còn frame đi xuống nằm trong response (`tx`). Kết nối TCP tới đích được giữ mở trên agent giữa các POST, còn “kênh” giữa agent và server chỉ là những request rời rạc được ghép lại bằng `cid`.")),

    ("h2", "1.5. Đóng khung (framing), base64 và ghép luồng (multiplexing)"),
    ("p", "Khi nhiều kết nối TCP dùng chung một kênh truyền, cần một quy tắc để bên nhận biết mỗi mẩu byte thuộc về kết nối nào. Quy tắc đơn giản nhất là **đóng khung có nhãn**: mỗi đơn vị dữ liệu gồm `cid` (định danh kết nối), loại frame (mở, dữ liệu, đóng đầu một chiều, lỗi) và payload. NetPivot chọn biểu diễn văn bản JSON: `{\"cid\": \"...\", \"d\": \"<base64>\"}` cho dữ liệu, `{\"cid\": \"...\", \"e\": 1}` cho tín hiệu EOF (nửa đường), và các lệnh điều khiển `open`/`close`."),
    ("figure", {"path": "report_assets/fig2_frames.png", "caption": "Hình 1.3. Nhiều luồng TCP được ghép vào một kênh bằng các frame có cid; base64 giữ payload nhị phân trong JSON"}),
    ("p", "Vì JSON chỉ chứa chuỗi Unicode, dữ liệu nhị phân phải được mã hoá base64. Mã hoá này rất dễ kiểm tra bằng mắt (chỉ cần in body request là thấy cấu trúc), đổi lại payload phình khoảng 33% và cần một bước giải mã ở mỗi phía. Một lựa chọn khác là khung nhị phân với trường độ dài tiền tố (ví dụ `len(4) | cid(8) | type(1) | payload`) và giao thức WebSocket để tận dụng kênh hai chiều thật sự — NetPivot giữ JSON cho mục đích học tập, còn phần đánh đổi và hướng nâng cấp được trình bày rõ ở Chương 2."),

    ("h2", "1.6. Lập trình socket đồng thời trong Python"),
    ("p", "Bốn khối kỹ thuật được dùng xuyên suốt trong NetPivot: (1) `socket`/`ssl` TCP client–server; (2) `http.server.ThreadingHTTPServer` cho các endpoint HTTP từng request, kèm socket TLS bọc ở đầu nhận; (3) `threading` với `Lock`/`Condition`/`Event`/`Queue` để mô hình hoá nhiều tunnel trong một tiến trình; (4) `http.client.HTTPSConnection` phía agent để gửi poll và `subprocess.run` cho lệnh `/exec`. Một khái niệm cần nắm là **socket là bộ ba trong không gian lưu trữ, không gian tên**; hai đầu một kết nối TCP có thể đóng một chiều (`shutdown(SHUT_WR)`) để gửi tín hiệu EOF tới đầu kia trong khi chiều ngược lại vẫn còn dữ liệu."),
    ("p", "Với mô hình đa tunnel, mỗi tunnel được hiện thực bằng các đối tượng hàng đợi (queue). Từ `CONNECT` đến khi đóng, tunnel cần chuyển ba loại sự kiện: dữ liệu từ client xuống (`up`), dữ liệu từ đích lên (`down`), và tín hiệu kết thúc. Một kênh C2 chỉ đọc được mỗi chiều một lần tại một thời điểm, nên mọi thứ phải qua hàng đợi duy nhất cho framer của server/agent. Đây cũng là nguồn gốc của **head-of-line blocking**: nếu một tunnel có nhiều dữ liệu đang chờ, nó có thể làm các tunnel khác chều thêm; chiến lược công bằng (round-robin giữa tunnel) sẽ được đề cập ở Chương 2."),

    # ------------------------------------------------------------------ CHƯƠNG 2
    ("pagebreak", None),
    ("h1", "CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG NETPIVOT"),
    ("h2", "2.1. Yêu cầu chức năng và phi chức năng"),
    ("table", {
        "caption": "Bảng 2.1. Yêu cầu của nguyên mẫu NetPivot",
        "headers": ["Nhóm", "Yêu cầu", "Cách hiện thực"],
        "widths": [2.6, 7.2, 5.7],
        "rows": [
            ["Chức năng", "HTTP thường qua proxy (absolute-URI)", "ProxyHandler đọc request line, chuyển thành origin-form, mở tunnel tới đích"],
            ["Chức năng", "HTTPS/TCP qua CONNECT", "Proxy mở tunnel theo route, trả 200, start 2 thread chuyển byte"],
            ["Chức năng", "Nhiều pivot theo phân đoạn", "PIVOT_AGENTS + PIVOT_ROUTES, dài nhất thắng, default agent"],
            ["Chức năng", "Nhiều luồng cùng lúc", "Frame có cid, Tunnel với queue up/down, mang trong body JSON"],
            ["Chức năng", "Nhận lệnh và thực thi", "/exec tạo task; agent chạy subprocess.run; trả rc/out"],
            ["Bảo mật", "Không lộ kênh cho người lạ", "Token HMAC + TLS có verify + certificate pin SHA-256"],
            ["Bảo mật", "Agent không lắng nghe", "Không bind port; mọi kênh đi ngược response poll"],
            ["Phi chức năng", "Chỉ dùng thư viện chuẩn Python", "socket, ssl, http.server, http.client, threading, queue, hashlib, hmac"],
            ["Phi chức năng", "Cấu hình bằng biến môi trường", "PIVOT_* đọc trong server.py và agent.py; không file bí mật"],
            ["Vận hành", "Dễ chẩn đoán", "GET /status trả JSON trạng thái từng agent, tunnel, frame"],
        ],
    }),

    ("h2", "2.2. Kiến trúc tổng thể"),
    ("p", "Hệ thống gồm hai thực thể chính và một lab mô phỏng. `server.py` chạy trên máy C2 ở mạng edge, nắm giữ **ba vai trò trong một tiến trình**: (1) C2 long-poll — mỗi agent có một listener HTTP/HTTPS riêng; (2) HTTP forward proxy trên cổng 8081 cho máy điều khiển; (3) bộ định tuyến CIDR chọn agent theo IP đích. `agent.py` chạy trên pivot host, hai chân: một chân ra edge để gọi C2 HTTPS, một chân vào phân đoạn đích để mở socket tới dịch vụ — và hoàn toàn không bind port."),
    ("figure", {"path": "report_assets/fig2_architecture.png", "caption": "Hình 2.1. Kiến trúc NetPivot: C2 long-poll đa pivot, HTTP proxy, tunnel CONNECT nhiều luồng; route CIDR chọn pivot theo đích"}),
    ("p", "Điểm đáng chú ý trong sơ đồ là kênh giữa agent và C2 chỉ mang **hai loại lưu lượng**: request poll (agent→server, body chứa rx + results + sid) và response poll (server→agent, chứa tx + tasks + more). Frame `open` cho một tunnel mới nằm trong response poll; frame `data` đi lên nằm trong request poll kế tiếp và đi xuống nằm trong response poll kế tiếp. Nói cách khác, toàn bộ giao thức chạy trên nền một cặp chữ ký HTTP: `POST /agent/poll` với header `X-Agent-Token` và `GET /status`. Không có cổng nào phải mở ngoài C2 và proxy."),

    ("h2", "2.3. Vòng đời một tunnel và bảng trạng thái"),
    ("p", "Mỗi tunnel bắt đầu khi proxy nhận một request cần egress (absolute-URI hoặc CONNECT). Proxy gọi `_open(host, port)` để lấy `(agent, tunnel)`, rồi đợi `tunnel.opened` tối đa `PIVOT_OPEN_TIMEOUT` (mặc định 20 s). Trong lúc đó, `_build_tx` của agent tương ứng sẽ phát frame `{\"cmd\":\"open\",\"cid\":...,\"host\":...,\"port\":...}` trong response poll kế tiếp và set `opened`. Agent nhận open, tạo đối tượng `Tunnel` phía mình, gọi `socket.create_connection`, rồi bắt đầu luồng `_reader` (target→proxy) và `_writer` (proxy→target). Khi một phía nhận EOF hoặc lỗi, nó phát frame `e` hoặc `err`; bên kia half-close socket tương ứng; khi cả hai chiều xong, frame `close` được gửi và tunnel bị loại khỏi bảng."),
    ("table", {
        "caption": "Bảng 2.2. Các frame và ngữ nghĩa trong giao thức NetPivot",
        "headers": ["Hướng", "Frame", "Ngữ nghĩa"],
        "widths": [2.7, 5.3, 7.5],
        "rows": [
            ["C2 → agent", '{"cid","cmd":"open","host","port"}', "Mở tunnel tới đích; agent tạo socket, bắt đầu đọc/ghi"],
            ["C2 → agent", '{"cid","d":"<base64>"}', "Chuyển byte từ client (proxy) xuống socket đích"],
            ["C2 → agent", '{"cid","e":1}', "Đánh dấu client hết dữ liệu; agent gửi EOF tới socket đích"],
            ["C2 → agent", '{"cid","cmd":"close"}', "Đóng tunnel; agent đóng socket, giải phóng bảng"],
            ["agent → C2", '{"cid","d":"<base64>"}', "Chuyển byte đọc từ đích (đã base64) lên proxy"],
            ["agent → C2", '{"cid","e":1}', "Đánh dấu đích hết dữ liệu; proxy half-close phía client"],
            ["agent → C2", '{"cid","err"}', "Lỗi khi mở/đọc socket đích"],
            ["agent → C2", '{"sid","rx":[...],"results":[...]}', "Body của POST /agent/poll; kèm danh sách kết quả task"],
            ["C2 → agent", '{"tx":[...],"tasks":[...],"more":false}', "Response poll; `more=true` khi còn frame vượt hạn mức batch"],
            ["server → đích", "TCP bytes", "Agent mở socket thật tới đích; không mã hoá thêm ở agent"],
        ],
    }),

    ("h2", "2.4. Định tuyến CIDR theo pivot"),
    ("p", "Yêu cầu định tuyến đặt ra khi có nhiều pivot ở các phân đoạn khác nhau: request tới một IP đích phải vào đúng pivot có thể tới IP đó. NetPivot dùng bảng `PIVOT_ROUTES` dạng `cidr=agent` phân tách bằng dấu phẩy, và một `default` agent. Khi nhận `host`, server gọi `_resolve_ip(host)` — nếu không phải IP, server phân giải bằng `socket.getaddrinfo(host)` trên máy C2 rồi mới tra bảng. `select_agent()` chuẩn hoá IPv4-mapped IPv6, so `ip in net` theo đúng phiên bản địa chỉ, route đầu tiên khớp sẽ thắng vì bảng được sắp giảm dần theo `prefixlen`; không khớp route nào thì rơi về `DEFAULT_AGENT`. Agent nhận **host gốc** (tên miền) trong frame `open` và tự `socket.create_connection((host, port))` — vì vậy việc phân giải DNS thực tế khi mở socket đích diễn ra **trên agent**, đúng theo DNS view của phân đoạn nó đứng."),
    ("table", {
        "caption": "Bảng 2.3. Bảng định tuyến sử dụng trong lab",
        "headers": ["CIDR", "Agent", "Phân đoạn", "Ví dụ đích"],
        "widths": [4.0, 2.4, 2.6, 6.4],
        "rows": [
            ["172.28.20.0/24", "pivot1", "DMZ", "wiki 172.28.20.30 (HTTP/HTTPS)"],
            ["172.28.40.0/24", "pivot2", "Core", "portal 172.28.40.60, vault 172.28.40.61"],
            ["default", "pivot1", "—", "tên miền không tra được trong bảng"],
        ],
    }),
    ("p", "Kiểm chứng bảo mật của route: container `np-att` **không có interface** nào trong mạng DMZ hay Core, nối trực tiếp tới `172.28.20.30` hoặc `172.28.40.60` đều trả `OSError: [Errno 101] Network unreachable`. Như vậy mọi kết nối tới hai phân đoạn này trong các thí nghiệm đều bắt buộc đi qua proxy `172.28.10.10:8081` và tiếp tục qua tunnel tới agent tương ứng — không có đường tắt nào làm sai lệch kết quả đo."),

    ("h2", "2.5. Thiết kế bảo mật: token, TLS và certificate pin"),
    ("p", "NetPivot dùng ba lớp bảo vệ độc lập. **Lớp 1 — token**: mọi request tới `/agent/poll`, `/exec`, `/status` phải có header `X-Agent-Token` khớp `PIVOT_TOKEN`; so sánh bằng `hmac.compare_digest` để tránh timing side-channel; sai bị trả `404` thay vì `401` để không tiết lộ endpoint tồn tại. Token không có giá trị mặc định trong mã nguồn — thiếu `PIVOT_TOKEN` thì agent dừng ngay lúc khởi động với thông báo và server từ chối mọi request (`token_ok` trả `False`). **Lớp 2 — TLS**: agent kết nối `https://c2.edge.lab:8443` và xác thực chuỗi chứng chỉ bằng CA lab (`PIVOT_CA`); server C2 dùng `ssl.SSLContext` với `TLSv1_2` tối thiểu. **Lớp 3 — certificate pin**: sau khi `HTTPSConnection.connect()` thành công, agent lấy DER của lá chứng chỉ server, băm SHA-256 và so với `PIVOT_PIN` (chuỗi hex 64 ký tự). Lệch một bit là ném `ssl.SSLError(\"certificate pin mismatch\")`."),
    ("p", "Một chi tiết tinh tế về vòng đời HTTP: agent dùng `http.client.HTTPSConnection` kiểu keep-alive. Nếu chỉ kiểm tra pin một lần lúc khởi tạo mà không kiểm tra ở mỗi lần kết nối lại, kẻ tấn công có thể chờ kết nối cũ đóng rồi chen vào giữa. Để tránh điều đó, NetPivot viết lớp `PinnedHTTPSConnection` ghi đè `connect()`: mỗi lần socket TLS được tạo mới (kể cả reconnect), pin đều được kiểm tra. Thí nghiệm 4 cho thấy pin sai bị chặn trước khi agent kịp gửi poll nào (`polls=0`, lỗi `certificate pin mismatch`), trong khi khi chỉ dùng CA lab hợp lệ mà không pin, agent vẫn chạy được 3 poll — chứng minh hai lớp hoạt động độc lập."),
    ("callout", ("Một bài học về `SSLContext` verify_mode", "Trong `ssl.create_default_context()`, `check_hostname=True` và `verify_mode=CERT_REQUIRED` là mặc định. Nếu ai đó tắt verify để “cho nhanh chạy”, token vẫn đi qua TLS nhưng có thể bị kẻ đứng giữa đọc được. Thí nghiệm pin sai cho thấy việc ép pin thực sự có tác dụng: agent không chỉ đọc chứng chỉ mà còn dừng trước bất kỳ request nào.")),

    ("h2", "2.6. Lựa chọn thiết kế: JSON + base64 so với khung nhị phân"),
    ("table", {
        "caption": "Bảng 2.4. So sánh hai phương án đóng khung",
        "headers": ["Tiêu chí", "JSON + base64 (NetPivot)", "Khung nhị phân + WebSocket/TLS"],
        "widths": [3.2, 6.2, 6.1],
        "rows": [
            ["Dễ đọc / debug", "Rất tốt: in body là thấy cấu trúc", "Kém: phải có công cụ/parser"],
            ["Hiệu suất payload", "Phình ~33%, tốn CPU encode/decode", "Không phình; trường độ dài nhỏ"],
            ["Ghép nhiều tunnel", "Có cid; cần giới hạn batch", "Có cid; có thể flow control per-stream"],
            ["Độ trễ phản hồi", "Giới hạn bởi nhịp poll/phản hồi", "Song công thật, gần như độ trễ mạng"],
            ["Tính tương thích tường lửa", "Tốt: trông như HTTP thường", "Tốt nếu nâng cấp TLS + HTTP/1.1"],
            ["Độ phức tạp cài đặt", "Thấp: thư viện chuẩn", "Cao hơn: cần parser frame, ping/pong, backpressure"],
        ],
    }),
    ("p", "NetPivot chọn JSON + base64 vì mục tiêu của đồ án là học cơ chế: mỗi bước có thể quan sát bằng `curl`, `docker logs` hoặc một đoạn Python 5 dòng. Cái giá phải trả được lượng hoá ở Chương 4: thông lượng 15,25 MB/s qua một tunnel và 31,19 MB/s khi mở 4 tunnel song song là đủ cho mục đích chứng minh khái niệm, dù còn xa mức trực tiếp trong lab (510 MB/s). Phần tối ưu nhịp phản hồi cho thấy yếu tố quyết định độ trễ không phải base64 mà là **độ trễ của vòng long-poll** — đây là phát hiện thực nghiệm chính của đồ án."),

    ("h2", "2.7. Đồng thời hoá: Lock, Condition, Queue và luồng đọc/ghi"),
    ("p", "Server giữ toàn bộ trạng thái của một agent trong một đối tượng `AgentState`: bảng `tunnels` ánh xạ cid → Tunnel; danh sách `tasks` chờ gửi; dict `results` lưu kết quả `/exec` theo id; các bộ đếm `polls`, `stats`. Một `threading.Lock` bảo vệ trạng thái này, còn một `threading.Condition` dựng trên cùng lock dùng để long-poll: `POST /agent/poll` vào giữ lock, xây frame, nếu chưa có gì để gửi thì `cond.wait(timeout=remaining)` cho tới khi `wake()` được gọi hoặc hết hạn."),
    ("p", "`wake()` (`cond.notify_all()`) được gọi ở nơi trạng thái đổi: proxy vừa tạo tunnel mới trong `_open`, proxy vừa đẩy dữ liệu từ client vào `tun.up` (trong `_relay` và `_do_absolute`), hoặc một request `/exec` mới. Ở chiều agent gửi lên, `poll_agent` gom `rx` vào `tun.down` trước vòng chờ rồi thoát ngay nếu `rx_had` — response về tức thì để proxy ghi dữ liệu ra client. Phía agent, mỗi tunnel có hai luồng riêng: `_writer` đọc `send_q` rồi ghi vào socket đích; `_reader` đọc socket đích rồi bỏ vào `out_q`. Nhờ tách luồng, việc socket đích tạm thời chưa đọc được không chặn vòng poll — agent có thể trả lời request poll kế tiếp mà không bị treo cả tiến trình. Các giới hạn `PIVOT_MAX_BYTES` (server) và `PIVOT_MAX_BYTES` (agent, mặc định 512 KiB) quy định kích thước tối đa mỗi batch rx/tx, tránh body HTTP quá lớn làm chậm những tunnel khác — đây là biện pháp đơn giản chống head-of-line blocking mà không cần scheduler phức tạp."),

    # ------------------------------------------------------------------ CHƯƠNG 3
    ("pagebreak", None),
    ("h1", "CHƯƠNG 3. CÀI ĐẶT NGUYÊN MẪU NETPIVOT"),
    ("h2", "3.1. Cấu trúc mã nguồn"),
    ("code", {"caption": "Bảng 3.1. Cấu trúc thư mục và số dòng chính (đo bằng wc -l)", "lang": "text", "text": """laptrinhmangcuoiki/
├── tunnel/
│   ├── common.py     21 dòng   TOKEN, CHUNK=32 KiB, base64 encode/decode
│   ├── server.py    576 dòng   C2 long-poll + HTTP proxy + route CIDR + /status
│   └── agent.py     391 dòng   agent HTTPS poll + PinnedHTTPSConnection + tunnel + /exec
├── lab/
│   ├── docker-compose.yml     3 mạng nội bộ: edge, dmz, core (internal: true)
│   ├── netem-compose.yml      lab phụ cho thí nghiệm RTT (tc netem)
│   ├── dnsserver.py  110 dòng  DNS A-record nội bộ cho zone *.lab
│   ├── certs/                 CA lab + chứng chỉ server, dmz, portal, vault
│   ├── scripts/
│   │   ├── exp_baseline.py  61 dòng   đo trực tiếp trong DMZ/Core
│   │   ├── bench_main.py   163 dòng   throughput, độ trễ, 4 tunnel, chặn route
│   │   ├── bench_netem.py  116 dòng   đo dưới 3 mức RTT
│   │   ├── exp_reject.py    94 dòng   token sai, pin sai, CA không pin
│   │   └── run_all.sh       35 dòng   chạy toàn bộ, ghi report_assets/*.json
│   └── www/                   index.html của wiki/portal/vault + big.bin 2 MiB
├── report_assets/             JSON kết quả đo + 9 hình PNG + bao_cao.html
└── scripts/
    ├── make_figures.py      392 dòng   vẽ hình từ JSON
    ├── build_report.py      688 dòng   sinh DOCX, PDF, Markdown
    └── report_content.py               nội dung báo cáo (file này)"""}),
    ("p", "Tổng cộng phần mã tunnel và script lab khoảng 1.500 dòng; toàn bộ bộ công cụ đo và sinh báo cáo khoảng 2.650 dòng. Mã dùng kiểu `from __future__ import annotations`, chú thích tiếng Việt, không phụ thuộc thư viện bên ngoài cho `tunnel/`. Các script đo dùng thư viện chuẩn Python; phần vẽ hình dùng `matplotlib`, phần sinh báo cáo dùng `python-docx` và `weasyprint` — những thư viện phục vụ trình bày, không tham gia đường truyền."),

    ("h2", "3.2. `tunnel/common.py` và `tunnel/server.py`"),
    ("p", "`common.py` giữ những định nghĩa nhỏ dùng chung: `TOKEN = os.environ.get(\"PIVOT_TOKEN\", \"\")`, `CHUNK = 32 * 1024` (32 KiB mỗi lần đọc/ghi socket), hai hàm `b64e`/`b64d` bọc `base64.b64encode`/`b64decode`. Không có token mặc định cứng trong mã — một quyết định có chủ ý để tránh vô tình chạy hệ thống với mật khẩu mẫu."),
    ("p", "`server.py` gồm ba khối. Khối thứ nhất là trạng thái và định tuyến: các hàm `register_agents(spec)`, `load_routes(spec)` (sắp route theo `prefixlen` giảm dần), `_resolve_ip(host)`, `select_agent(host)` trả về tên agent. Khối thứ hai là `AgentState` và `poll_agent(state, body)`: tiếp nhận `sid`, `rx`, `results` từ agent; nếu agent khác `sid` cũ thì reset `tunnels`; sau đó xây `tx` bằng `_build_tx`, lấy `tasks` đang chờ, rồi đi vào vòng long-poll với `Condition`. Khối thứ ba là các handler HTTP: `C2Handler` cho `/agent/poll` và `/exec`, `ProxyHandler` cho absolute-URI và `CONNECT`, `TLSServer` bọc socket TLS cho các listener HTTPS."),
    ("code", {"caption": "Đoạn 3.1. Vòng long-poll trong poll_agent — điểm quyết định độ trễ (tunnel/server.py)", "lang": "python", "text": """poll_start = time.monotonic()
while True:
    tx, more = _build_tx(state)              # open/data/e/close cho các tunnel
    with state.lock:
        tasks, state.tasks = state.tasks, []
        if tx or tasks or more or rx_had:
            break                            # có việc ngay -> trả response
        # rảnh: kênh active thì chờ ngắn, kênh idle thì giữ HOLD
        limit = ACTIVE_HOLD if state.tunnels else HOLD
        remaining = limit - (time.monotonic() - poll_start)
        if remaining <= 0:
            break
        state.cond.wait(timeout=remaining)   # wake() khi có tunnel/dữ liệu mới
# trả {"tx": tx, "tasks": tasks, "more": more}"""}),
    ("p", "Cấu trúc trên cho thấy hai chế độ chờ: khi chưa có tunnel nào (`state.tunnels` rỗng), request được giữ tới `HOLD` (mặc định 1,0 s) — agent không tốn request liên tục mà việc mới vẫn được đánh thức ngay bằng `wake()`. Khi đang có tunnel hoạt động, server chờ tối đa `ACTIVE_HOLD` (0,02 s) rồi trả response dù không có gì, để agent có cơ hội gửi `rx` lên trong request kế tiếp — đây là mẹo giảm độ trễ mà Chương 4 đo được: 26 ms so với 1.129 ms nếu để nhầm `HOLD` 1 s cho cả lúc đang truyền."),
    ("p", "`ProxyHandler` là nơi hiện thực hai chế độ của HTTP proxy. Với `CONNECT host:port`, handler tách host/port (dùng `rpartition(\":\")`, `strip(\"[]\")` cho địa chỉ IPv6), gọi `_open(host, port)` (chọn agent theo route, tạo tunnel, notify, đợi `opened`), trả `HTTP/1.1 200 Connection Established` rồi chạy `_relay(tun)` với hai luồng: luồng client→agent đọc `recv(32768)` từ socket client và đẩy vào `tun.up`; luồng agent→client đọc `tun.down.get()` và `sendall` ra client. Với absolute-URI (`do_GET`/`do_POST`/`do_HEAD` cùng trỏ vào `_do_absolute`), handler kiểm tra scheme `http://`, dựng request origin-form kèm tập header tối thiểu (`Host`, `User-Agent`, `Accept`, `Accept-Language`, `Content-Type`, `Content-Length`, `Authorization`, `Cookie`, `Referer`, `Connection: close`), đẩy toàn bộ vào `tun.up` kèm `None`, gọi `wake()`, rồi ghi nguyên byte từ `tun.down` ra client — không cố parse response HTTP, nhờ vậy proxy trung thành với mọi định dạng response server đích gửi về."),
    ("code", {"caption": "Đoạn 3.2. Proxy chọn pivot theo CIDR rồi đợi tunnel mở (tunnel/server.py, lược giản)", "lang": "python", "text": """def _open(host: str, port: int):
    agent_name = select_agent(host)                 # longest-prefix CIDR
    state = REGISTRY[agent_name]
    tun = Tunnel(host, port, agent_name)
    with state.lock:
        state.tunnels[tun.cid] = tun
        state.cond.notify_all()                     # đánh thức long-poll
    if not tun.opened.wait(OPEN_TIMEOUT):           # chờ frame open được gửi đi
        with state.lock:
            state.tunnels.pop(tun.cid, None)
        raise TimeoutError("agent không mở tunnel kịp")
    return state, tun"""}),
    ("p", "Các listener HTTPS được dựng bằng `TLSServer` — lớp con của `ThreadingHTTPServer` ghi đè `get_request()` để bọc socket đã accept bằng `ssl_context.wrap_socket(server_side=True)`. Nhờ đó cùng một handler phục vụ cả HTTP (dùng cho lab/debug) lẫn HTTPS (dùng cho agent thật). Cổng và protocol của từng agent được khai báo trong `PIVOT_AGENTS` dạng `tên:http[:https]`, ví dụ `pivot1:8080:8443,pivot2:8082:8442`; khi chạy server in ra dòng `[server] agent=pivot1 C2=http://0.0.0.0:8080 C2=https://0.0.0.0:8443` để dễ đối chiếu."),

    ("h2", "3.3. `tunnel/agent.py`: poll, tunnel và thực thi lệnh"),
    ("p", "Agent khởi tạo `Agent()`; nếu `PIVOT_TOKEN` rỗng thì dừng ngay với thông báo `[agent] thiếu PIVOT_TOKEN`. Agent dùng `sid = os.environ.get(\"PIVOT_SID\", socket.gethostname())` làm định danh phiên. Vòng lặp `loop()` gọi `poll_once()` liên tục: mỗi lần, nó lấy kết quả `/exec` đã xong, thu `rx` từ các tunnel, gửi `POST /agent/poll` với body `{\"sid\", \"rx\", \"results\"}`, chạy các task mới nhận, xử lý `tx` trả về, rồi tính `busy` để quyết định có nghỉ `POLL_DELAY` hay không. Lỗi HTTP 404 được chuyển thành `Rejected` để vòng lặp ngoài đặt `alive=False` và in `[agent] token sai -> dừng.`; lỗi mạng tạm thời thì ngủ `ERROR_BACKOFF` (0,5 s) rồi thử lại."),
    ("p", "Lớp `Tunnel` phía agent là trái tim của việc chuyển byte. Khởi tạo: `socket.create_connection((host, port), timeout=10)`. Hai luồng được bật ngay: `_writer` lặp `data = send_q.get()`; nếu là `None` thì `shutdown(SHUT_WR)` và thoát; ngược lại gửi hết. `_reader` lặp `sock.recv(32768)`; đặt từng mẩu vào `out_q`; khi `recv` trả `b\"\"` hoặc lỗi thì đặt cờ `out_eof`/`error`. Hàm `take(budget)` được vòng poll gọi để lấy ra tối đa `budget` byte dữ liệu đang chờ, kèm các tín hiệu `e`/`err` tương ứng, đóng gói thành frame. Hàm `feed(data, eof)` được gọi khi có frame `d`/`e` từ server: nếu `eof` thì đặt `in_eof` để `_writer` gửi `shutdown(SHUT_WR)`."),
    ("code", {"caption": "Đoạn 3.3. Kiểm tra certificate pin ở mỗi lần kết nối TLS (tunnel/agent.py, lược giản)", "lang": "python", "text": """class PinnedHTTPSConnection(http.client.HTTPSConnection):
    def connect(self):
        super().connect()
        der = self.sock.getpeercert(binary_form=True)
        got = hashlib.sha256(der).hexdigest()
        if hmac.compare_digest(got, EXPECTED_PIN):
            return
        self.sock.close()
        raise ssl.SSLError("certificate pin mismatch")"""}),
    ("p", "Vì `HTTPSConnection.connect()` là điểm duy nhất mở socket TLS, việc ghi đè tại đây bảo đảm pin được kiểm tra cả lần đầu lẫn sau mỗi lần reconnect. Agent cũng xác thực hostname và chuỗi CA thông qua `ssl.create_default_context(cafile=PIVOT_CA)`; `PIVOT_INSECURE=1` chỉ dành cho thí nghiệm và không được dùng trong cấu hình lab chính. Nếu đặt `PIVOT_UNPRIV=1`, subprocess của `/exec` được hạ xuống user `nobody` (UID 65534) bằng một đoạn Python nhỏ gọi `os.setgid`/`os.setuid` trước `execvp(\"/bin/sh\", [\"sh\", \"-c\", cmd])` — đúng ngữ nghĩa “không chạy lệnh với quyền root” trong container pivot."),
    ("p", "Hàm `handle_tx(frames)` xử lý từng frame: `cmd=open` tạo tunnel mới nếu `cid` chưa tồn tại (bắt lỗi `OSError` thành frame `err`); `cmd=close` gọi `tun.close()` và xoá khỏi dict; frame `d`/`e` gọi `tun.feed(b64d(d), e)`. Hàm `collect_rx()` duyệt toàn bộ tunnel, gọi `take(budget)` cho tới khi hết `RX_BYTES` (512 KiB), tạo frame `d` hoặc `e` hoặc `err`, và dọn các tunnel đã đóng cả hai chiều. Cấu trúc này tránh mọi vòng lặp chặn: mỗi lần poll chỉ làm một lượng việc có giới hạn."),

    ("h2", "3.4. Môi trường lab Docker ba phân đoạn"),
    ("figure", {"path": "report_assets/fig4_docker.png", "caption": "Hình 3.1. Lab Docker: edge (np-c2, np-dns, np-att), DMZ (np-agent1, np-wiki), Core (np-agent2, np-portal, np-vault)"}),
    ("p", "`lab/docker-compose.yml` định nghĩa ba mạng `edge`, `dmz`, `core` với `internal: true` để không có NAT ra Internet và không có kết nối chéo ngoài các interface được khai báo. `np-c2` chỉ nằm trên edge (172.28.10.10), publish cổng 8081 cho host; `np-att` chỉ nằm trên edge (172.28.10.20), không có route tới DMZ/Core. `np-agent1` có hai interface — `172.28.10.11` (edge) và `172.28.20.11` (dmz); `np-agent2` có `172.28.10.12` (edge) và `172.28.40.11` (core). Nginx phục vụ `wiki` (`172.28.20.30`), `portal` (`172.28.40.60`, kèm `big.bin` 2 MiB) và `vault` (`172.28.40.61`) đều dùng chứng chỉ do CA lab ký."),
    ("table", {
        "caption": "Bảng 3.2. Cấu hình chính của lab chính (lab/docker-compose.yml)",
        "headers": ["Container", "Địa chỉ", "Vai trò", "Biến môi trường / ghi chú"],
        "widths": [2.3, 3.5, 3.4, 6.3],
        "rows": [
            ["np-c2", "172.28.10.10", "C2 + proxy", "PIVOT_AGENTS=pivot1:8080:8443,pivot2:8082:8442; PIVOT_ROUTES=172.28.20.0/24=pivot1,172.28.40.0/24=pivot2,default=pivot1; PIVOT_HOLD=1.0; publish 8081"],
            ["np-att", "172.28.10.20", "máy điều khiển", "Chỉ interface edge; chạy bench/exp từ đây"],
            ["np-agent1", "172.28.10.11 / 172.28.20.11", "pivot1 (DMZ)", "PIVOT_C2=https://c2.edge.lab:8443; PIVOT_SID=agent-dmz-01; PIVOT_UNPRIV=1"],
            ["np-agent2", "172.28.10.12 / 172.28.40.11", "pivot2 (Core)", "PIVOT_C2=https://c2.edge.lab:8442; PIVOT_SID=agent-core-02"],
            ["np-wiki", "172.28.20.30", "đích DMZ", "nginx :80 và :443, cert dmz.pem (SAN wiki.dmz.lab, 172.28.20.30)"],
            ["np-portal", "172.28.40.60", "đích Core", "nginx :80/:443, cert portal.pem, big.bin 2 MiB"],
            ["np-vault", "172.28.40.61", "đích Core", "nginx :443, cert vault.pem (vault.core)"],
        ],
    }),
    ("p", "Chứng chỉ lab được tạo sẵn bằng OpenSSL, gồm CA `NetPivot Lab Root CA`, lá `server.pem` (CN `c2.edge.lab`, SAN DNS `c2.edge.lab`, IP `172.28.10.10`), `dmz.pem`, `portal.pem`, `vault.pem`, hiệu lực từ 18/12/2026. `np-dns` chạy `lab/dnsserver.py` trả bản ghi A cho các tên trong `PIVOT_DNS` (`wiki.dmz.lab`, `portal.internal`, `vault.core`, `c2.edge.lab`). Cả `*.pem` lẫn `*.key` đều là chứng chỉ tự ký **chỉ dùng trong lab**, được giữ kèm để tái lập đúng pin `PIVOT_PIN` đã cấu hình. Nếu sinh lại chứng chỉ mới bằng OpenSSL (Phụ lục D), cần cập nhật `PIVOT_PIN` trong `docker-compose.yml` theo băm SHA-256 của `server.pem` mới."),
    ("p", "Lab phụ cho thí nghiệm RTT nằm ở `lab/netem-compose.yml`: `nb-c2` (172.29.10.10), `nb-agent1`, `nb-portal` (172.29.40.60) và `nb-att` (172.29.10.20) có thêm capability `NET_ADMIN` để chạy `tc qdisc add dev eth0 root netem delay <ms>/2` — đặt độ trễ một chiều bằng nửa RTT mong muốn. Image `netpivot/netem:local` (dựng từ `lab/Dockerfile.netem`, dựa trên Alpine + `tc`/iproute2) được build trước khi chạy `run_all.sh`."),

    ("h2", "3.5. Kịch bản chạy và thu thập số đo"),
    ("p", "Toàn bộ thực nghiệm tái lập bằng một lệnh `bash lab/scripts/run_all.sh` từ thư mục repo. Script thực hiện theo thứ tự: (1) `docker compose up -d --build` cho lab chính; (2) chạy `exp_baseline.py` *từ trong* `np-portal` và `np-wiki` để có số đo trực tiếp đứng cạnh đích (baseline); (3) chạy `bench_main.py` từ `np-att` — tải 2 MiB qua CONNECT+TLS tới portal 3 lần, đo 20 request HTTP nhỏ qua proxy tới wiki, mở 4 tunnel đồng thời, thử kết nối trực tiếp tới DMZ/Core để chứng minh bị chặn, đọc `/status` trước/sau; (4) chạy `exp_reject.py` cho 4 kịch bản token/pin; (5) dựng lab netem, chạy `bench_netem.py` cho 3 mức RTT; (6) ghi toàn bộ JSON vào `report_assets/`. Các bước tốn thời gian nhất là build image netem, còn đo đạc chỉ mất vài chục giây vì mạng Docker nội bộ rất nhanh."),
    ("callout", ("Vì sao đo từ trong `np-att`?", "Nếu chạy curl từ host qua cổng publish `127.0.0.1:8081`, kết quả đo sẽ phụ thuộc thêm vào đường NAT của Docker trên host và rất khó tách biệt. Đặt client đo *trong* container `np-att` giúp số liệu phản ánh đúng đường đi: att → proxy (172.28.10.10:8081) → C2 → agent → đích, đúng mô hình mạng mà đồ án muốn nghiên cứu. Mọi số liệu trong Chương 4 đều lấy từ cách đo này.")),

    # ------------------------------------------------------------------ CHƯƠNG 4
    ("pagebreak", None),
    ("h1", "CHƯƠNG 4. MÔ PHỎNG VÀ THỬ NGHIỆM"),
    ("h2", "4.1. Kịch bản chức năng"),
    ("numbered", [
        "**Kịch bản 1 — Pivot một tầng (HTTP absolute-URI):** từ `np-att`, `curl -x http://172.28.10.10:8081 http://172.28.20.30/`. Proxy chọn pivot1 theo route 172.28.20.0/24, gửi frame open + request xuống agent1; agent1 mở socket tới wiki, đọc body, gửi rx lên; proxy trả nguyên văn response cho att. Kết quả mong đợi: HTTP 200, nội dung `<h1>Wiki kỹ thuật — phân đoạn DMZ</h1>` (368 byte).",
        "**Kịch bản 2 — Pivot hai tầng (HTTPS CONNECT):** từ `np-att`, `curl` (hoặc socket TLS trong bench_main) gửi `CONNECT 172.28.40.60:443`, dùng CA lab để xác thực nginx portal ở đầu kia. Proxy chọn pivot2 theo route 172.28.40.0/24; TLS bắt tay xuyên qua agent2 tới portal; tải `big.bin` 2 MiB. Kết quả mong đợi: `200 Connection Established`, TLS verify thành công, 2.097.152 byte về đủ, chứng chỉ portal hiện đúng CN/SAN — không phải chứng chỉ do C2 hay agent ký.",
        "**Kịch bản 3 — Định tuyến theo CIDR và cách ly:** thử mở kết nối trực tiếp từ `np-att` tới `172.28.20.30:80` và `172.28.40.60:80`; mong đợi `Network unreachable`. Kiểm tra `/status` trên C2 để thấy route table và agent nào đang online.",
        "**Kịch bản 4 — Nhiều tunnel song song:** mở 4 luồng CONNECT+TLS cùng lúc, mỗi luồng tải 2 MiB tới portal qua pivot2; mong đợi cả 4 hoàn tất, không lỗi, tổng thời gian thành tường nhỏ hơn đáng kể so với chạy tuần tự — minh họa multiplexing theo `cid`.",
        "**Kịch bản 5 — Thực thi lệnh qua C2:** `POST /exec` trên listener của pivot1 (`172.28.10.10:8080`) với lệnh `id -u; wget -qO- http://172.28.20.30/ | grep -o '<h1>[^<]*'`; mong đợi kết quả trả về UID 65534 (người không có đặc quyền) và tiêu đề trang wiki — chứng tỏ lệnh chạy *trên* pivot1 và pivot1 dùng được đường mạng của nó.",
        "**Kịch bản 6 — Từ chối token và certificate pin sai:** bốn biến thể agent (token đúng/pin đúng; token sai; pin sai; chỉ CA lab không pin) chạy trong 2,5 s và đếm số poll thành công. Thêm một biến thể `N4`: gọi `/exec` với token sai phải nhận 404 và không có tiến trình nào chạy.",
    ]),
    ("p", "Kết quả thực thi các kịch bản 1–5 đúng như mong đợi. Kiểm chứng `/exec` từ `np-att` mất khoảng 1,0 s mỗi lệnh — gần đúng một chu kỳ `HOLD` 1 s cộng thời gian thực thi, do task mới chỉ được gắn vào response poll kế tiếp. Đây là bằng chứng trực tiếp cho thấy nhịp long-poll là thành phần chi phối độ trễ trong cấu hình mặc định (xem tiếp mục 4.3). Nội dung trả về của hai pivot khác nhau ở tiêu đề trang: pivot1 thấy `Wiki kỹ thuật — phân đoạn DMZ`, pivot2 thấy `Portal quản trị nội bộ — phòng Tài chính`; cùng UID 65534 do cấu hình `PIVOT_UNPRIV=1` ở agent1 và mặc định `nobody` khi chạy lệnh từ cùng user container."),

    ("h2", "4.2. Thí nghiệm 1 — Thông lượng, độ trễ và nhiều tunnel"),
    ("p", "Bảng dưới đây tập hợp số đo chính từ `report_assets/bench_main.json` và hai file baseline, thực hiện ngày 18/12/2026. Ba lần tải 2 MiB qua proxy mất lần lượt 0,1375 s; 0,1348 s; 0,1461 s — trung vị 0,138 s, tương đương **15.249,5 KB/s ≈ 15,25 MB/s**. Thời gian phân tách: kết nối TCP tới proxy ~1–2 ms; `CONNECT` được trả gần như tức thời; bắt tay TLS xuyên qua tunnel mất ~27 ms; byte đầu của response xuất hiện ở ~90 ms sau khi bắt đầu; phần còn lại là thời gian truyền 2 MiB."),
    ("table", {
        "caption": "Bảng 4.1. Kết quả đo chính trên lab ba phân đoạn (đơn vị thời gian: giây; thông lượng KB/s)",
        "headers": ["Phép đo", "Trung vị", "Các giá trị / ghi chú"],
        "widths": [5.4, 3.0, 7.1],
        "rows": [
            ["Tải 2 MiB qua CONNECT+TLS (pivot2 → portal), 3 lần", "0,138 s\n15.249,5 KB/s", "0,1375 / 0,1348 / 0,1461 s; ttfb 0,090–0,093 s; TLS 0,026–0,028 s; connect 0,001–0,002 s"],
            ["4 tunnel song song, mỗi tunnel 2 MiB", "0,269 s\n31.188,8 KB/s", "Tổng 8 MiB; các tunnel xong lần lượt 0,073 / 0,135 / 0,199 / 0,262 s; 26 poll của pivot2"],
            ["20 request HTTP nhỏ qua proxy (wiki, 368 B)", "26,31 ms", "min 24,68 ms; p95 27,07 ms; mean 26,17 ms"],
            ["Baseline trực tiếp trong Core: 2 MiB", "0,0041 s\n510.689 KB/s", "0,0035–0,0043 s (lab loopback, ~510 MB/s)"],
            ["Baseline trực tiếp trong Core: HTTP nhỏ", "0,38 ms", "p95 0,49 ms; body 328 B"],
            ["Baseline trực tiếp trong DMZ: HTTP nhỏ", "0,35 ms", "p95 0,65 ms; body 368 B"],
            ["Kết nối trực tiếp từ att tới DMZ/Core", "—", "OSError: [Errno 101] Network unreachable (cả wiki và portal)"],
            ["POST /exec qua C2 pivot1 (từ att)", "~1,0 s", "rc=0, out='65534\\n<h1>Wiki kỹ thuật — phân đoạn DMZ\\n'"],
        ],
    }),
    ("figure", {"path": "report_assets/fig4_bench.png", "caption": "Hình 4.1. Thông lượng (2 MiB) và độ trễ request nhỏ: trực tiếp so với qua proxy 1 tunnel và 4 tunnel"}),
    ("p", "Kiểm chứng tính đúng đắn của mô hình multiplexing: trong một lần tải 2 MiB, `/status` của pivot2 ghi nhận **43 poll**, **212 frame rx**, **18 frame tx** và 6.310.287 byte chuyển xuống. Tức trung bình mỗi request poll mang ~5 frame rx (~49 KiB) và mỗi response poll mang không đầy 1 frame tx — cả hai đều nằm dưới hạn mức `PIVOT_MAX_FRAMES` 48 và `PIVOT_MAX_BYTES` 1 MiB, nên thông lượng bị giới hạn bởi nhịp trao đổi chứ không phải bởi batch. Mỗi cửa sổ request–response (43 poll mất 0,138 s) chỉ chở được khoảng 49 KiB dữ liệu; với 4 tunnel song song, pivot2 chỉ cần 26 poll trong 0,269 s vì mỗi poll đã chở dữ liệu của nhiều `cid` cùng lúc — đúng kỳ vọng của multiplexing. Trong lúc kênh rảnh, bộ đếm `idle_polls` tăng 9 lần."),

    ("callout", ("Đọc số liệu: vì sao 4 tunnel nhanh hơn?", "Một tunnel đơn chịu giới hạn bởi cấu trúc tuần tự request→response của long-poll: agent chỉ gửi rx khi nhận request poll kế tiếp. Bốn tunnel cùng mở tận dụng việc nhiều luồng được bơm song song vào cùng một response poll, lấp đầy thời gian chết giữa hai request; tổng thông lượng tăng từ 15,25 lên 31,19 MB/s. Tuy vậy lợi ích tăng chậm dần và bị chặn bởi hạn mức 1 MiB/batch (48 frame) — nếu mở 16 tunnel, giới hạn batch sẽ thành nút cổ chai rõ rệt.")),

    ("h2", "4.3. Thí nghiệm 2 — Nhịp long-poll và độ trễ (khám phá chính)"),
    ("p", "Thí nghiệm tối ưu được tiến hành riêng trên cùng lab, đo 20 request HTTP nhỏ qua proxy absolute-URI (att → :8081 → pivot1 → wiki) với ba cấu hình liên tiếp. Kết quả được lưu ở `report_assets/latency_optimization.json` và vẽ ở Hình 4.2. Cấu hình đầu tiên — để nguyên logic “mỗi agent chỉ có một request poll đang mở và server giữ request tới `HOLD` 1,0 s rồi mới xử lý” — cho trung vị **1.129,22 ms**, đúng bằng một chu kỳ HOLD cộng thời gian xử lý. Đây là thiết kế tự nhiên của long-poll rỗng nhưng lại gây thảm hoạ cho một HTTP proxy: mỗi request client phải chờ gần một giây."),
    ("p", "Bước cải tiến thứ hai gom ba thay đổi: (a) `ACTIVE_HOLD=0,05 s` khi đang có tunnel; (b) đặt `TCP_NODELAY` trên socket proxy để gói response nhỏ không bị thuật toán Nagle gộp chờ; (c) trả response poll **ngay** khi agent vừa gửi rx (`rx_had=True`) thay vì tiếp tục chờ cho đủ `HOLD`. Trung vị giảm từ 1.129 ms xuống **57,4 ms** — gần 20 lần. Bước thứ ba hạ `ACTIVE_HOLD` xuống 0,02 s và giữ hai thay đổi còn lại: trung vị còn **26,0 ms**, p95 27,9 ms. Đây là cấu hình cuối cùng được dùng cho toàn bộ số liệu ở mục 4.2 (lần chạy cuối ghi nhận trung vị 26,31 ms; chênh lệch nhỏ giữa hai lần đo do tải nền của host)."),
    ("figure", {"path": "report_assets/fig4_latency.png", "caption": "Hình 4.2. Ba bước tối ưu nhịp phản hồi: 1.129,2 ms → 57,4 ms → 26,0 ms (n=20 mỗi cấu hình, min–p95)"}),
    ("p", "Vì sao không xuống được nữa? Với cấu hình 20 ms, độ trễ gồm: thời gian server xử lý request HTTP (~1 ms), một vòng long-poll bị chặn bởi chờ agent (≤ 20 ms), thời gian agent bơm rx vào poll kế tiếp và giải mã base64, cộng thời gian proxy trả response. Nếu giảm `ACTIVE_HOLD` về 0, server sẽ trả response rỗng liên tục khi tunnel rảnh — biến long-poll thành busy-poll và tăng số request vô ích. Mức 20 ms là điểm cân bằng hợp lý cho lab nội bộ; với mạng thực có RTT lớn hơn, giá trị này sẽ bị chi phối bởi RTT và nên cân nhắc chuyển sang WebSocket để loại bỏ hẳn vòng chờ. Đây là một phát hiện thiết kế có thể khái quát cho mọi hệ thống reverse tunnel dựa trên HTTP polling: **độ trễ không nằm ở băng thông mà nằm ở chu kỳ trao đổi**."),

    ("h2", "4.4. Thí nghiệm 3 — Ảnh hưởng của RTT (tc netem)"),
    ("p", "Trong mạng thực, đường từ máy điều khiển tới C2 không phải 0,1 ms mà thường 20–200 ms. Để định lượng, lab phụ `netem-compose.yml` đặt `tc qdisc ... netem delay D/2` trên `eth0` của `nb-att` (độ trễ một chiều bằng nửa RTT), rồi lặp lại phép đo tải 2 MiB qua CONNECT+TLS ba lần cho mỗi mức D = 0, 20, 80 ms. Bảng 4.2 và Hình 4.3 trình bày kết quả: RTT đo được là 0,07 ms (mức 0), 10,16 ms và 40,28 ms (do bước chia đôi một chiều và chồng giao thức). Lưu ý `netem` đặt ở phía att nên nó tác động lên cả request poll và ACK của luồng client, còn kênh C2↔agent trong lab phụ vẫn ~0 ms — đây là mô hình đơn giản hoá, không đại diện cho mạng public thật nơi cả hai chặng đều có RTT."),
    ("table", {
        "caption": "Bảng 4.2. Ảnh hưởng của netem tới tải 2 MiB qua CONNECT+TLS (3 lần lấy trung vị)",
        "headers": ["netem", "RTT đo (SYN→SYN-ACK)", "Tổng thời gian", "Thông lượng", "ttfb", "TLS"],
        "widths": [1.7, 3.2, 2.4, 2.8, 2.6, 2.6],
        "rows": [
            ["0 ms", "0,07 ms", "0,138 s", "15.181,6 KB/s", "0,090–0,094 s", "0,026–0,031 s"],
            ["20 ms", "10,16 ms", "0,216 s", "9.705,2 KB/s", "0,146–0,154 s", "0,057 s"],
            ["80 ms", "40,28 ms", "0,580 s", "3.613,4 KB/s", "0,329–0,336 s", "0,148 s"],
        ],
    }),
    ("figure", {"path": "report_assets/fig4_netem.png", "caption": "Hình 4.3. Thông lượng tải 2 MiB giảm từ 15.182 KB/s còn 3.613 KB/s khi RTT tăng 0,07 → 40,28 ms"}),
    ("p", "Phân tích: phần thời gian tăng thêm tập trung ở hai chỗ. Thứ nhất, bắt tay TLS cần tối thiểu hai vòng khứ hồi; ở RTT 40 ms thời gian TLS tăng từ 26 ms lên 148 ms (≈ 3,5 vòng), khớp bản chất của handshake TLS 1.2/1.3. Thứ hai, TCP khởi đầu với cửa sổ tắc nghẽn nhỏ; ở RTT lớn, cửa sổ cần nhiều vòng RTT để mở rộng đủ cho 2 MiB. Tuy vậy mức 3,6 MB/s vẫn cao hơn nhiều so với dự đoán nếu mỗi 64 KiB phải chờ một vòng RTT (2 MiB / 64 KiB × 40 ms = 1,28 s): nhờ batching — nhiều frame `rx`/`tx` được gom trong một poll trong quá trình agent gửi dữ liệu — hệ thống dùng được nhiều hơn một “cửa sổ” dữ liệu cho mỗi vòng. Với HTTP nhỏ, độ trễ sẽ tăng tuyến tính theo RTT (mỗi request cần ít nhất ~1,5 RTT giữa client và đích cộng chờ agent), điều này củng cố kết luận ở mục 4.3."),

    ("h2", "4.5. Thí nghiệm 4 — Token sai, certificate pin sai, chỉ CA"),
    ("p", "Script `lab/scripts/exp_reject.py` chạy từ `np-att`, mỗi kịch bản spawn một tiến trình con dùng đúng lớp `Agent()` của `agent.py` với biến môi trường thay đổi, ghi lại số lần `post_json` thành công, cờ `alive` và thông điệp lỗi sau 2,5 s. Kết quả (lưu `report_assets/reject.json`) ở Bảng 4.3. Kịch bản A (token đúng, pin đúng) chạy 3 poll thành công, `alive=true`. Kịch bản B (token sai) không có poll nào, `alive=false`, `rejected=true`, lỗi `rejected (HTTP 404)` — C2 trả 404 theo thiết kế và agent tự dừng. Kịch bản C (token đúng, pin sai `00…00`) cũng 0 poll, `alive` còn true nhưng lỗi `certificate pin mismatch` ném ra từ `connect()`: agent không bao giờ gửi dữ liệu nào lên kênh. Kịch bản D (token đúng, CA lab hợp lệ, không pin) chạy 3 poll — xác nhận lớp xác thực CA vẫn hoạt động độc lập với pin."),
    ("table", {
        "caption": "Bảng 4.3. Kết quả bốn kịch bản xác thực (thời gian chạy 2,5 s mỗi kịch bản)",
        "headers": ["Kịch bản", "Token", "Pin", "Số poll", "alive", "Kết quả / lỗi"],
        "widths": [3.4, 1.9, 1.6, 1.6, 1.5, 5.5],
        "rows": [
            ["A — đúng hết", "đúng", "đúng", "3", "true", "Chạy bình thường"],
            ["B — sai token", "sai", "đúng", "0", "false", "rejected (HTTP 404); agent dừng"],
            ["C — sai pin", "đúng", "sai 00…00", "0", "true (vòng lặp)", "certificate pin mismatch; không gửi poll nào"],
            ["D — chỉ CA, không pin", "đúng", "không đặt", "3", "true", "Vẫn xác thực chuỗi CA + hostname → OK"],
        ],
    }),
    ("p", "Hai nhận xét rút ra. Một là, trả 404 cho token sai vừa đủ kín đáo (không phân biệt “sai token” với “không có endpoint”), vừa đủ rõ cho agent tự dừng thay vì thử lại vô hạn. Hai là, pin là lớp phòng thủ theo chiều sâu: kể cả khi CA bị lộ hoặc kẻ tấn công mua được chứng chỉ hợp lệ cho `c2.edge.lab`, agent vẫn từ chối kết nối nếu chứng chỉ không đúng giá trị SHA-256 đã cấu hình. Cả hai hành vi đều được quan sát trực tiếp từ tiến trình agent thật, không phải kịch bản giả lập."),

    ("h2", "4.6. Thảo luận, giới hạn và hướng nâng cấp"),
    ("p", "Kết quả thực nghiệm khẳng định ba luận điểm thiết kế. (1) **Đảo chiều khởi tạo là khả thi và đủ dùng**: agent không mở cổng nào, chỉ dùng kết nối HTTPS đi ra, vậy mà `att` vẫn truy cập được dịch vụ HTTPS của Core với chứng chỉ đầu-cuối hợp lệ — bằng chứng là chứng chỉ portal được xác thực bởi CA lab ở phía client, không phải bởi C2. (2) **Đa pivot bằng CIDR là rẻ và rõ ràng**: chỉ một bảng vài dòng, nhưng cho phép mở rộng sang nhiều phân đoạn, nhiều pivot, thậm chí nhiều tuyến dự phòng (thêm route dài hơn để ưu tiên). (3) **Độ trễ của tunnel polling nằm ở nhịp phản hồi, không ở băng thông**: thí nghiệm 4.3 cho thấy chỉ cần đổi cách server trả response là giảm 40 lần độ trễ; băng thông qua một tunnel đơn đủ lớn cho tác dụng thực tế."),
    ("p", "Giới hạn cần nêu thẳng. Thứ nhất, JSON + base64 làm phình ~1/3 payload và tốn CPU serialize ở cả hai phía; ở thông lượng hàng trăm MB/s, chi phí này sẽ thành nút cổ chai. Thứ hai, mỗi request poll chỉ một chiều dữ liệu — response không chở được tx cho tới khi agent gửi request kế tiếp — nên mô hình là bán song công theo chu kỳ; agent không thể chủ động đẩy dữ liệu lên mà không có request đang chờ, và khi proxy muốn gửi nhiều dữ liệu xuống, nó phụ thuộc nhịp poll của agent. Thứ ba, `ThreadingHTTPServer` tạo một thread cho mỗi client; lab chỉ có vài client nhưng trong sản xuất cần `asyncio` hoặc giới hạn thread. Thứ tư, chưa có cơ chế backpressure theo từng tunnel: một tunnel tải nặng có thể chiếm hết hạn mức `PIVOT_MAX_BYTES` của một batch; giải pháp đơn giản là round-robin mỗi tunnel một frame mỗi lượt, hoặc nâng cấp lên flow-control per-stream. Thứ năm, lab netem chỉ đặt trễ trên phía att, không mô phỏng mất gói, jitter hay RTT trên chặng C2↔agent — kết quả RTT chỉ nên đọc như xu hướng định tính."),
    ("p", "Hướng nâng cấp hợp lý: (a) chuyển kênh C2↔agent sang WebSocket trên TLS (stream nhị phân, song công thật, ping/pong heartbeat), giữ nguyên tầng ánh xạ `cid` và route; (b) dùng khung nhị phân có trường độ dài và một trường `stream_id`, có thể tái dùng ý tưởng HTTP/2 bởi `h2` hoặc WebSocket subprotocol; (c) áp dụng `asyncio` cho proxy để phục vụ nhiều client nhẹ; (d) thêm thuật toán chọn frame round-robin giữa các tunnel và tham số credit window để chống nghẽn; (e) bổ sung TLS cho proxy (đang có `PIVOT_PROXY_TLS=1` nhưng chưa bật mặc định trong lab) khi triển khai ngoài mạng tin cậy."),

    # ------------------------------------------------------------------ KẾT LUẬN
    ("pagebreak", None),
    ("h1", "KẾT LUẬN"),
    ("p", "Đồ án đặt câu hỏi: làm sao để một máy điều khiển bên ngoài vẫn dùng được đường ra và tầm nhìn mạng của một máy nằm sau NAT, để thực hiện network pivoting và lateral movement qua đường hầm HTTP/HTTPS. Báo cáo đã đi từ cơ sở lý thuyết (NAT/PAT, HTTP proxy absolute-URI và CONNECT, C2 long-poll, đóng khung và multiplexing, bảo mật TLS/pin) tới thiết kế và cài đặt nguyên mẫu NetPivot bằng Python thuần, rồi kiểm chứng bằng một lab Docker ba phân đoạn với hai pivot."),
    ("p", "Ba kết quả chính được khẳng định bằng số đo: (1) token + TLS + certificate pin bảo vệ kênh đúng như thiết kế — token sai bị 404 và agent dừng, pin sai bị chặn trước khi gửi poll nào; (2) định tuyến CIDR theo longest-prefix đưa từng request vào đúng pivot, và từ `att` không có đường nào khác tới các phân đoạn đích; (3) độ trễ của tunnel polling bị quyết định bởi nhịp phản hồi, không phải băng thông: chỉ cần trả response ngay khi có dữ liệu và hạ sát `ACTIVE_HOLD` về 20 ms là trung vị request nhỏ giảm từ 1.129 ms còn 26 ms, trong khi một tunnel vẫn đạt 15,25 MB/s và bốn tunnel song song đạt 31,19 MB/s trong lab nội bộ."),
    ("p", "Giới hạn và hướng phát triển đã được nêu rõ: JSON + base64 gây phình và tốn CPU; nhịp poll tạo bán song công; chưa có backpressure per-stream; netem chỉ mô phỏng một chặng. Phiên bản tiếp theo nên dùng WebSocket/TLS với khung nhị phân, proxy `asyncio`, scheduler công bằng giữa tunnel, và các phép đo trên mạng có RTT thật ở cả hai chặng để đánh giá độ bền của thiết kế."),
    ("callout", ("Bài học lớn nhất", "Một đường hầm HTTP trông như “chỉ thêm băng thông” lại thực chất là **bài toán về chu kỳ trao đổi và quản lý trạng thái**. NetPivot dùng kênh HTTP như hai hàng đợi chữ ký mà bên nào cũng phải tự mở socket thật cho đầu kia; phần khó nhất không phải mã hoá, mà là giữ các trạng thái mở/đóng/nửa-đóng nhất quán khi hai bên chỉ gặp nhau qua những request rời rạc.")),

    # ------------------------------------------------------------------ TÀI LIỆU THAM KHẢO
    ("pagebreak", None),
    ("h1", "TÀI LIỆU THAM KHẢO"),
    ("refs", [
        "R. Fielding, M. Nottingham, J. Reschke (eds.), HTTP Semantics, RFC 9110 (STD 97), IETF, 2022. Đặc tả phương thức CONNECT và ngữ nghĩa proxy.",
        "R. Fielding, M. Nottingham, J. Reschke (eds.), HTTP/1.1, RFC 9112 (STD 99), IETF, 2022. Dạng request line absolute-form và tunnel qua HTTP/1.1.",
        "W. Eddy (ed.), Transmission Control Protocol (TCP), RFC 9293 (STD 7), IETF, 2022. Mô hình kết nối, cửa sổ, half-close.",
        "P. Srisuresh, K. Egevang, Traditional IP Network Address Translator (Traditional NAT), RFC 3022, IETF, 2001. Bảng ánh xạ NAT/PAT và giới hạn kết nối vào.",
        "K. Egevang, P. Srisuresh, The IP Network Address Translator (NAT) Terminology, RFC 2663, IETF, 1999.",
        "M. Leech, M. Ganis, Y. Lee, R. Kuris, D. Koblas, L. Jones, SOCKS Protocol Version 5, RFC 1928, IETF, 1996. So sánh proxy tầng 5 với HTTP proxy.",
        "J. Rescorla, The Transport Layer Security (TLS) Protocol Version 1.2, RFC 5246, IETF, 2008; E. Rescorla, TLS 1.3, RFC 8446, IETF, 2018.",
        "S. Josefsson, The Base64 Encoding Scheme, RFC 4648, IETF, 2006.",
        "Python Software Foundation, socket — Low-level networking interface; ssl — TLS/SSL wrapper for socket objects; http.server; http.client; threading; queue. Python 3.12 Documentation, 2024.",
        "Python Software Foundation, ipaddress — IPv4/IPv6 manipulation library; hmac — Keyed-Hashing for Message Authentication; hashlib. Python 3.12 Documentation, 2024.",
        "C. Hunt, Pivot for Penetration Testers / tài liệu kỹ thuật về pivoting, port forwarding và tunnel qua HTTP. Red Team Notes, 2021 (tài liệu tham khảo khái niệm).",
        "Docker Inc., Docker Compose Specification — networks, internal, capability NET_ADMIN cho container. Tài liệu trực tuyến, 2025.",
        "iproute2 project, tc-netem(8) — Network Emulator for Linux traffic control. Trang man, 2024.",
        "OpenSSL Project, openssl-x509(1), openssl-req(1), openssl-ca(1). Tài liệu OpenSSL 3.x.",
    ]),

    # ------------------------------------------------------------------ PHỤ LỤC
    ("pagebreak", None),
    ("h1", "PHỤ LỤC A. HƯỚNG DẪN CHẠY NHANH"),
    ("code", {"caption": "Phụ lục A.1. Dựng lab và tái lập toàn bộ số liệu", "lang": "bash", "text": """# 1) Dựng lab chính (ba mạng nội bộ) — cần Docker Compose v2
cd lab
docker compose -p netpivot up -d --build

# 2) Xem log các thành phần
docker logs np-c2 | tail -n 20
docker logs np-agent1 | tail -n 20
docker logs np-agent2 | tail -n 20

# 3) Chạy lại toàn bộ thí nghiệm, ghi JSON vào ../report_assets
bash scripts/run_all.sh

# 4) Vẽ lại hình và sinh báo cáo (từ thư mục repo)
python3 scripts/make_figures.py
PYTHONPATH=scripts python3 scripts/build_report.py

# 5) Dừng lab
docker compose -p netpivot down
docker compose -p netpivot-bench -f netem-compose.yml down --remove-orphans"""}),
    ("p", "Biến môi trường cần thiết có thể truyền nhanh bằng `docker compose run` hoặc tạo file `.env` cạnh `docker-compose.yml`. Với trình duyệt chạy trên host, có thể publish proxy ra `127.0.0.1:8081` (đã khai báo `ports: [\"8081:8081\"]` cho `np-c2`) rồi cấu hình SOCKS/HTTP proxy `127.0.0.1:8081`; khi đó cần thêm route của host tới DMZ/Core hoặc dùng `curl` với `--resolve` — cách đơn giản nhất vẫn là chạy `curl` trong container `np-att` như các kịch bản."),

    ("h1", "PHỤ LỤC B. DANH MỤC BIẾN MÔI TRƯỜNG"),
    ("table", {
        "caption": "Phụ lục B.1. Biến môi trường của server.py",
        "headers": ["Biến", "Mặc định", "Ý nghĩa"],
        "widths": [4.2, 2.6, 8.7],
        "rows": [
            ["PIVOT_TOKEN", "(bắt buộc)", "Token chia sẻ; thiếu token thì mọi request C2 bị 404"],
            ["PIVOT_AGENTS", "pivot1:8080:8443", "Danh sách agent: tên:cổng_http[:cổng_https], cách nhau dấu phẩy"],
            ["PIVOT_ROUTES", "172.28.20.0/24=pivot1,...", "Bảng CIDR=agent; mặc định default=pivot1"],
            ["PIVOT_PROXY_PORT", "8081", "Cổng HTTP proxy cho client"],
            ["PIVOT_MAX_FRAMES", "48", "Số frame tối đa trong một response poll"],
            ["PIVOT_MAX_BYTES", "1048576", "Byte dữ liệu tối đa trong một batch tx"],
            ["PIVOT_HOLD", "1.0", "Thời gian giữ long-poll khi chưa có tunnel"],
            ["PIVOT_ACTIVE_HOLD", "0.02", "Thời gian giữ long-poll khi có tunnel đang hoạt động"],
            ["PIVOT_OPEN_TIMEOUT", "20", "Giây chờ frame open được agent xác nhận"],
            ["PIVOT_TLS_CERT/KEY", "certs/server.pem / .key", "Chứng chỉ TLS của listener C2"],
            ["PIVOT_PROXY_TLS", "0", "Bật TLS cho cổng proxy khi = 1"],
        ],
    }),
    ("table", {
        "caption": "Phụ lục B.2. Biến môi trường của agent.py",
        "headers": ["Biến", "Mặc định", "Ý nghĩa"],
        "widths": [4.2, 2.6, 8.7],
        "rows": [
            ["PIVOT_TOKEN", "(bắt buộc)", "Token phải khớp server; thiếu thì agent dừng ngay lúc khởi động"],
            ["PIVOT_C2", "http://127.0.0.1:8080", "URL listener C2 (https://... để bật TLS)"],
            ["PIVOT_SID", "hostname", "Định danh phiên agent; đổi sid sẽ reset tunnel cũ phía server"],
            ["PIVOT_CA", "(không)", "CA để xác thực chứng chỉ server C2"],
            ["PIVOT_PIN", "(không)", "SHA-256 hex DER của lá chứng chỉ C2; rỗng = không pin"],
            ["PIVOT_EXEC", "1", "Cho phép thực thi lệnh /exec khi = 1"],
            ["PIVOT_UNPRIV", "0", "Hạ lệnh /exec xuống nobody (UID 65534) khi = 1"],
            ["PIVOT_MAX_BYTES", "524288", "Byte tối đa trong mỗi batch rx gửi lên"],
            ["PIVOT_POLL", "0", "Nghỉ giữa hai poll khi không bận (giây)"],
            ["PIVOT_BACKOFF", "0.5", "Nghỉ khi lỗi mạng tạm thời (giây)"],
        ],
    }),

    ("h1", "PHỤ LỤC C. MỘT SỐ ĐOẠN MÃ TIÊU BIỂU"),
    ("code", {"caption": "Phụ lục C.1. Cấu hình định tuyến theo longest-prefix (tunnel/server.py)", "lang": "python", "text": """def load_routes(spec: str) -> list[tuple[ipaddress.IPv4Network, str]]:
    routes = []
    for item in spec.split(","):
        item = item.strip()
        if not item or item.startswith("default="):
            if item.startswith("default="):
                DEFAULT_AGENT = item.split("=", 1)[1].strip()
            continue
        cidr, name = item.split("=", 1)
        routes.append((ipaddress.ip_network(cidr.strip(), strict=False), name.strip()))
    routes.sort(key=lambda r: r[0].prefixlen, reverse=True)   # dài nhất thắng
    return routes

def select_agent(host: str) -> str:
    ip = _resolve_ip(host)                    # None nếu là tên miền
    if ip is not None:
        for net, name in ROUTES:
            if ip in net:
                return name
    return DEFAULT_AGENT"""}),
    ("code", {"caption": "Phụ lục C.2. Proxy xử lý CONNECT (tunnel/server.py, lược giản)", "lang": "python", "text": """def do_CONNECT(self):
    host, port = self._parse_authority(self.path)   # 'host:port'
    try:
        state, tun = _open(host, port)
    except TimeoutError:
        return self._simple(504, "tunnel open timeout")
    self.wfile.write(b"HTTP/1.1 200 Connection Established\\r\\n\\r\\n")
    self.wfile.flush()
    self._relay(tun)                                 # 2 thread: client<->agent

def _relay(self, tun):
    client = self.connection
    def client_to_agent():
        try:
            while True:
                b = client.recv(CHUNK)
                if not b:
                    break
                tun.up.put(b)
                tun.state.wake()
        finally:
            tun.up.put(None)                         # EOF phía client
    def agent_to_client():
        try:
            while True:
                b = tun.down.get()
                if b is None:
                    break
                client.sendall(b)
        finally:
            try: client.shutdown(socket.SHUT_WR)
            except OSError: pass
    t1 = threading.Thread(target=client_to_agent, daemon=True)
    t2 = threading.Thread(target=agent_to_client, daemon=True)
    t1.start(); t2.start(); t1.join(); t2.join()"""}),
    ("code", {"caption": "Phụ lục C.3. Agent xử lý frame và thu rx (tunnel/agent.py, lược giản)", "lang": "python", "text": """def handle_tx(self, frames):
    for f in frames:
        cmd = f.get("cmd")
        if cmd == "open":
            cid = f["cid"]
            if cid not in self.tunnels:
                self.tunnels[cid] = Tunnel(cid, f["host"], int(f["port"]))
        elif cmd == "close":
            tun = self.tunnels.pop(f.get("cid"), None)
            if tun: tun.close()
        elif "cid" in f and f["cid"] in self.tunnels:
            self.tunnels[f["cid"]].feed(b64d(f["d"]) if "d" in f else b"", bool(f.get("e")))

def collect_rx(self):
    frames, budget = [], RX_BYTES               # 512 KiB
    for cid, tun in list(self.tunnels.items()):
        chunks, ended, err, closed = tun.take(budget)
        for data in chunks:
            frames.append({"cid": cid, "d": b64e(data)})
            budget -= len(data)
            if budget <= 0: break
        if ended:  frames.append({"cid": cid, "e": 1})
        if err:    frames.append({"cid": cid, "err": err})
        if closed: self.tunnels.pop(cid, None)
        if budget <= 0: break
    return frames"""}),

    ("h1", "PHỤ LỤC D. TÁI LẬP CHỨNG CHỈ LAB"),
    ("code", {"caption": "Phụ lục D.1. Tạo CA và chứng chỉ cho các dịch vụ (OpenSSL 3.x)", "lang": "bash", "text": """cd lab/certs
# CA lab (hiệu lực dài, chỉ dùng trong lab)
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.pem \\
  -days 3650 -subj "/CN=NetPivot Lab Root CA"

# Chứng chỉ server C2 (SAN DNS + IP)
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=c2.edge.lab"
openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial \\
  -out server.pem -days 3650 -extfile <(printf "subjectAltName=DNS:c2.edge.lab,IP:172.28.10.10")

# Pin SHA-256 của lá chứng chỉ server (đưa vào PIVOT_PIN cho agent)
openssl x509 -in server.pem -outform DER | sha256sum | awk '{print $1}'

# Chứng chỉ cho các dịch vụ đích (SAN theo tên + IP)
#   dmz.pem    CN=wiki.dmz.lab      SAN DNS:wiki.dmz.lab, IP:172.28.20.30
#   portal.pem CN=portal.internal   SAN DNS:portal.internal, IP:172.28.40.60
#   vault.pem  CN=vault.core        SAN DNS:vault.core, IP:172.28.40.61"""}),
    ("p", "Ba chứng chỉ dịch vụ đích được dùng để chứng minh TLS đầu-cuối: client (`att`) xác thực chuỗi CA lab và đúng tên/IP của dịch vụ đích mà không cần tin C2 hay agent. Thư mục `lab/certs` là bộ chứng chỉ tự ký dành riêng cho lab, kèm cả khoá riêng để `docker compose up` chạy lại được ngay; tuyệt đối không dùng bộ khoá này ngoài lab. Khi sinh lại chứng chỉ, làm theo Phụ lục D rồi cập nhật `PIVOT_PIN` cho khớp."),
]
