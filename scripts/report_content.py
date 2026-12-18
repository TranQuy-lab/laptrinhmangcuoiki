# -*- coding: utf-8 -*-
"""Nội dung báo cáo đồ án Lập trình mạng — Network Pivoting qua HTTP/HTTPS tunnel."""

TITLE = "NGHIÊN CỨU VÀ MÔ PHỎNG KỸ THUẬT NETWORK PIVOTING QUA ĐƯỜNG HẦM HTTP/HTTPS TRONG KỊCH BẢN DI CHUYỂN NGANG"
SUBTITLE = "Đồ án môn Lập trình mạng — nguyên mẫu pivot-stealth: C2 HTTP polling, egress proxy và tunnel TCP qua CONNECT"
SHORT_TITLE = "Network Pivoting qua đường hầm HTTP/HTTPS trong kịch bản di chuyển ngang"
REPO_URL = "https://github.com/TranQuy-lab/laptrinhmangcuoiki"
DATE_TEXT = "Thành phố Hồ Chí Minh, tháng 12 năm 2026"

BLOCKS = [
    # ------------------------------------------------------------------ TÓM TẮT
    ("h1", "TÓM TẮT"),
    ("p", "Trong mạng doanh nghiệp hiện đại, phần lớn máy trạm và máy chủ nội bộ nằm sau NAT hoặc tường lửa, không có địa chỉ IP công khai và không nhận được kết nối TCP khởi tạo từ bên ngoài. Bài toán đặt ra cho đồ án là: làm thế nào để một máy điều khiển bên ngoài vẫn sử dụng được đường ra Internet của một máy nằm bên trong, đồng thời mở được các kết nối TCP tới dịch vụ đích — nói cách khác là thực hiện **network pivoting** và **lateral movement** qua một đường hầm HTTP/HTTPS. Đồ án nghiên cứu cơ chế NAT/PAT, HTTP proxy (absolute-URI và `CONNECT`), mô hình command-and-control (C2) dạng polling, kỹ thuật đóng khung (framing) và ghép nhiều luồng TCP (multiplexing) trên một kênh truyền duy nhất."),
    ("p", "Sản phẩm là nguyên mẫu `pivot-stealth` viết bằng Python thuần: `server.py` cung cấp C2 HTTP (cổng 18443) và HTTP proxy (cổng 18081); `agent.py` chạy trên pivot host, chủ động gọi ra server theo chu kỳ, nhận task và frame, sau đó mở socket tới đích và chuyển byte thô cho tunnel `CONNECT`. Hệ thống được kiểm chứng trong môi trường loopback và mô hình Docker hai mạng tách biệt. Kết quả đo mới ngày 18/12/2026 cho thấy request `http://example.com/` qua proxy trả về 200 với 577 byte (trung vị 1,144 s), request HTTPS qua `CONNECT` trả về 200 (trung vị 1,463 s), lệnh `/exec` trả về đúng UID/kernel của pivot host (trung vị 0,995 s); token sai bị từ chối với mã 404, và khi agent chưa kết nối proxy trả 503. Báo cáo cũng phân tích các đánh đổi kỹ thuật: độ trễ do nhịp poll 1 s, chi phí base64 khoảng 33%, hiện tượng head-of-line blocking khi nhiều luồng TCP dùng chung một hàng đợi, và hướng nâng cấp lên WebSocket/TLS với khung nhị phân có độ dài tiền tố."),
    ("p", "**Từ khoá:** network pivoting, lateral movement, HTTP tunnel, HTTPS CONNECT, C2 polling, TCP multiplexing, NAT traversal, Lập trình mạng."),

    # ------------------------------------------------------------------ ABBREVIATIONS
    ("h1", "DANH MỤC TỪ VIẾT TẮT"),
    ("table", {
        "caption": "Bảng 0.1. Các từ viết tắt dùng trong báo cáo",
        "headers": ["Từ viết tắt", "Nguyên nghĩa / Giải thích"],
        "widths": [3.2, 12.3],
        "rows": [
            ["C2", "Command and Control — kênh điều khiển máy bị kiểm soát"],
            ["NAT / PAT", "Network Address Translation / Port Address Translation"],
            ["TCP / UDP", "Transmission Control Protocol / User Datagram Protocol"],
            ["TLS", "Transport Layer Security (giao thức mã hoá tầng vận chuyển)"],
            ["CONNECT", "Phương thức của HTTP proxy để mở một tunnel TCP trong suốt"],
            ["SOCKS5", "Giao thức proxy tầng 5 (RFC 1928), hỗ trợ TCP/UDP"],
            ["MITM", "Man-in-the-Middle — kẻ đứng giữa"],
            ["WSS", "WebSocket Secure (WebSocket chạy trên TLS)"],
            ["API", "Application Programming Interface"],
            ["RTT", "Round-Trip Time — thời gian một vòng khứ hồi mạng"],
            ["CID", "Connection Identifier — định danh luồng trong một tunnel"],
            ["SSH", "Secure Shell"],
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
    ("p", "Một máy tính trong mạng LAN thường chỉ có địa chỉ riêng như `192.168.1.15` hoặc `10.0.0.5`. Khi máy đó truy cập Internet, router biên thực hiện NAT/PAT: thay địa chỉ nguồn bằng địa chỉ công khai và ghi lại ánh xạ cổng trong một bảng tạm thời. Nhờ bảng đó, gói tin trả về mới được chuyển đúng về máy gốc. Tuy nhiên, nếu một máy bên ngoài chủ động gửi kết nối vào địa chỉ riêng của máy đó thì gói tin không có mục tương ứng trong bảng NAT và bị loại bỏ. Đây là lý do vì sao các dịch vụ nội bộ như web nội bộ, SSH, cơ sở dữ liệu hay dashboard quản trị không thể truy cập trực tiếp từ xa nếu thiếu port-forward hoặc VPN."),
    ("p", "Kỹ thuật **network pivoting** giải quyết mâu thuẫn này bằng cách biến một máy nằm sau NAT thành điểm trung chuyển: máy đó chủ động mở kết nối ra ngoài tới một server điều khiển, rồi dùng kết nối đã mở để nhận lệnh và chuyển tiếp dữ liệu tới các tài nguyên trong mạng nội bộ. Khi kết hợp với **lateral movement** — di chuyển ngang qua nhiều máy trong cùng mạng — pivot host trở thành bàn đạp để quan sát, truy cập và kiểm chứng luồng dữ liệu giữa các phân đoạn. Trong phạm vi môn Lập trình mạng, đề tài này chạm tới gần như toàn bộ các khối kiến thức cốt lõi: socket TCP/UDP, mô hình client–server, HTTP, proxy, TLS, lập trình đa luồng, xử lý sự kiện bằng `select`, và ảnh hưởng của NAT cùng địa chỉ IP tới thiết kế giao thức."),
    ("p", "Điểm khiến đề tài thú vị về mặt kỹ thuật là sự xuất hiện của **TCP bên trong HTTP**: một giao thức vốn chạy trên TCP lại được dùng làm vật chứa cho nhiều kết nối TCP khác. Khi `curl` mở một kết nối HTTPS qua proxy, nó gửi `CONNECT` rồi để TLS tự bắt tay xuyên suốt tới server đích; proxy và agent chỉ chuyển byte mà không thể đọc nội dung. Đồng thời, vì kênh điều khiển chỉ là các request HTTP ngắn theo nhịp poll, nhiều luồng TCP đồng thời phải được đóng gói thành từng frame và ghép lại theo `cid` (connection id). Những chi tiết tưởng như nhỏ — lấy mẫu `select` mỗi 20 ms, đổi `sid` khi agent khởi động lại, hay một khoá `threading.Lock` cho mỗi phiên — quyết định hệ thống có chạy đúng hay không."),

    ("h2", "Mục tiêu của đồ án"),
    ("bullet", [
        "Làm rõ cơ chế NAT/PAT, lý do phía sau NAT phải là bên khởi tạo kết nối, và quan hệ giữa proxy, tunnel, reverse tunnel, C2 polling trong bài toán lateral movement.",
        "Phân tích ngữ nghĩa HTTP proxy: request dạng absolute-URI cho `http://`, phương thức `CONNECT` cho `https://` hoặc TCP bất kỳ, và vì sao TLS vẫn được bảo toàn đầu-cuối.",
        "Thiết kế và cài đặt nguyên mẫu `pivot-stealth` bằng Python thuần, gồm C2 HTTP, egress proxy, tunnel TCP nhiều luồng được đóng khung bằng JSON + base64, và cơ chế thực thi lệnh `/exec`.",
        "Mô phỏng, kiểm thử các kịch bản chức năng và lỗi: agent kết nối, GET/HTTPS CONNECT qua proxy, thực thi lệnh, token sai, thiếu agent, khởi động lại, hai request song song.",
        "Đo thời gian phản hồi, phân tích nguyên nhân độ trễ, so sánh với proxy trực tiếp và SOCKS5, đồng thời đề xuất hướng nâng cấp lên WSS và khung nhị phân có flow control.",
    ]),

    ("h2", "Phạm vi, phương pháp và đóng góp"),
    ("p", "Toàn bộ thực nghiệm được thực hiện trong môi trường lab do người học tự dựng: các tiến trình server, agent và đích chạy trên cùng máy hoặc trong các container Docker thuộc hai mạng tách biệt. Mã nguồn chỉ dùng thư viện chuẩn của Python 3.12; không có thư viện mạng bên thứ ba trong bản `pivot-stealth`. Luồng kiểm thử dùng `curl` làm client, `example.com` cùng một HTTP/HTTPS server giả lập làm đích, và các script shell để quan sát log, thời gian, mã phản hồi."),
    ("p", "Phương pháp gồm bốn bước: (1) nghiên cứu tài liệu RFC 9110, RFC 9293, RFC 3022, RFC 1928 và tài liệu Python; (2) dựng nguyên mẫu nhỏ cho từng thành phần — một GET qua proxy, rồi `CONNECT`, rồi vòng lặp agent và `/exec`; (3) hợp nhất thành hệ thống hoàn chỉnh và chạy kịch bản kiểm thử; (4) đo, phân tích kết quả và ghi nhận giới hạn. Đóng góp chính của đồ án gồm: một mô hình tham chiếu dễ đọc cho HTTP tunneling; bộ mã nguồn ngắn gọn, chạy được trên Linux/Windows; bộ kịch bản demo và số liệu đo; và phần phân tích các đánh đổi thiết kế để làm nền cho phiên bản dùng WebSocket/TLS."),
    ("callout", ("Góc nhìn xuyên suốt", "Đồ án không xem proxy, tunnel và C2 là ba thứ rời rạc. Chúng là ba lớp của cùng một ý tưởng: **đảo chiều chiều khởi tạo kết nối**. Agent phải là bên gọi ra trước; mọi thứ còn lại — task, kết quả, frame tunnel — chỉ là payload được nhét vào những lần gọi ra đó.")),

    # ------------------------------------------------------------------ CHƯƠNG 1
    ("pagebreak", None),
    ("h1", "CHƯƠNG 1. CƠ SỞ LÝ THUYẾT VÀ BÀI TOÁN NETWORK PIVOTING"),
    ("h2", "1.1. NAT/PAT và giới hạn của kết nối đi vào"),
    ("p", "NAT (Network Address Translation) ra đời để giải quyết tình trạng cạn địa chỉ IPv4 và cho phép nhiều máy trong mạng riêng dùng chung một địa chỉ công cộng. Với PAT (Port Address Translation), router không chỉ đổi địa chỉ IP mà còn đổi số cổng nguồn, nhờ đó nhiều kết nối đồng thời từ các máy khác nhau có thể được phân biệt. RFC 3022 mô tả cơ chế này và cũng nêu rõ giới hạn: NAT chỉ chuyển được gói tin thuộc về một kết nối đã có mục trong bảng ánh xạ; kết nối mới đi từ ngoài vào địa chỉ riêng không có mục nào để tra cứu."),
    ("figure", {"path": "report_assets/fig1_nat.png", "caption": "Hình 1.1. NAT/PAT: kết nối đi ra tạo mục ánh xạ tạm thời; kết nối không hẹn đi vào bị loại bỏ"}),
    ("p", "Hãy xét một máy agent có địa chỉ `10.0.0.5`, cổng nguồn `53422`, gửi SYN tới server `203.0.113.10:443`. Router biên ghi vào bảng NAT một mục như `10.0.0.5:53422 ↔ 203.0.113.7:61001`, sau đó gửi gói tin ra ngoài với địa chỉ nguồn mới. Khi server trả lời tới `203.0.113.7:61001`, router tra bảng, đổi ngược địa chỉ đích thành `10.0.0.5:53422` và chuyển vào mạng LAN. Cơ chế này hoạt động tốt cho lưu lượng đi ra, nhưng một kết nối TCP mới do server khởi tạo tới `10.0.0.5:22` sẽ không có mục tương ứng và bị firewall/NAT loại bỏ. Ngay cả khi router có chức năng port-forward, việc mở một cổng vào mạng nội bộ cũng làm tăng bề mặt tấn công và thường bị chính sách mạng doanh nghiệp chặn."),
    ("p", "Từ ràng buộc đó hình thành nguyên tắc thiết kế cốt lõi của reverse tunnel: **phía sau NAT phải chủ động mở kết nối ra ngoài trước**. Khi kết nối đã được thiết lập và duy trì trong bảng NAT, dữ liệu hai chiều có thể đi trên kết nối đó mà không cần bất kỳ cổng vào nào. Server bên ngoài không “gọi vào” agent; thay vào đó, agent định kỳ gọi ra server và server trả lời kèm công việc cần làm. Đây chính là cơ sở của C2 polling và reverse HTTP tunnel."),
    ("callout", ("Trực giác NAT", "Bảng NAT giống như danh sách khách đã đăng ký ra vào một toà nhà. Chỉ người đã đăng ký đi ra mới được bảo vệ quay vào; người lạ từ ngoài gõ cửa mà không có tên trong danh sách sẽ bị chặn. Agent phải tự mình “đăng ký” trước, rồi mới có thể nhận thư hồi âm.")),

    ("h2", "1.2. Network Pivoting và Lateral Movement"),
    ("p", "**Pivoting** là kỹ thuật dùng một máy đã truy cập được làm điểm trung chuyển để tới các máy hoặc dịch vụ mà máy điều khiển không với tới trực tiếp. Trong mạng phẳng truyền thống, pivot thường gặp ở dạng SSH local port forwarding (`ssh -L`) hoặc SOCKS proxy (`ssh -D`). Với HTTP/HTTPS, pivot thường được thực hiện qua một HTTP proxy nằm trên máy đã kiểm soát: trình duyệt hoặc `curl` gửi request tới proxy, proxy mở kết nối tới đích và chuyển dữ liệu ngược lại."),
    ("p", "**Lateral movement** là bước di chuyển ngang trong mạng sau khi đã có một chỗ đứng ban đầu. Trong một bài kiểm thử mô phỏng, máy điều khiển không nằm trong mạng nội bộ; nó chỉ thấy được một server trung gian. Pivot host mở kết nối ra server trung gian, còn máy điều khiển gửi traffic vào server đó. Như vậy về mặt logic, máy điều khiển “nhìn thấy” mạng nội bộ thông qua con mắt của pivot host: các kết nối TCP tới `10.0.0.20:22`, `10.0.0.30:3306` hay `example.com:443` đều xuất phát từ IP của pivot host. Đây là điểm phân biệt quan trọng giữa proxy thông thường (chạy trên máy có IP công khai) và pivot proxy (egress qua máy nạn nhân)."),
    ("p", "Trong báo cáo này, các thuật ngữ được dùng thống nhất như sau: **server điều khiển** là máy chạy `server.py` (C2 + proxy), **pivot host** là máy chạy `agent.py`, **máy điều khiển** là nơi gọi `curl` hoặc công cụ khác, và **đích** là dịch vụ cuối cùng mà tunnel muốn tới. Cần phân biệt rõ ba tuyến: (a) agent → server điều khiển (kênh C2), (b) máy điều khiển → server điều khiển qua proxy (kênh điều khiển proxy), (c) agent → đích (kết nối do agent mở hộ)."),
    ("table", {
        "caption": "Bảng 1.1. So sánh các kiểu pivot thường gặp",
        "headers": ["Tiêu chí", "SSH local forward", "SOCKS5 (ssh -D)", "HTTP proxy + CONNECT (đồ án)"],
        "widths": [3.2, 4.0, 4.0, 4.1],
        "rows": [
            ["Cần cổng vào trên pivot host", "Không", "Không (nếu reverse)", "Không"],
            ["Giao thức ứng dụng hỗ trợ", "Mọi TCP", "TCP và UDP (tuỳ triển khai)", "HTTP/HTTPS và TCP bất kỳ qua CONNECT"],
            ["Mã hoá mặc định", "Có (SSH)", "Có (SSH)", "Kênh C2 hiện dùng HTTP thô; TLS đầu-cuối ở đích"],
            ["Dùng được từ curl/browser", "Cần cấu hình thêm", "Cần tùy chọn socks", "Có sẵn tùy chọn `-x`"],
            ["Độ phức tạp triển khai", "Thấp", "Thấp", "Trung bình — phải tự quản lý session và frame"],
            ["Khả năng quan sát/giảng dạy", "Trung bình", "Thấp", "Cao — thấy rõ từng request HTTP, frame JSON"],
        ],
    }),

    ("h2", "1.3. HTTP proxy: absolute-URI và CONNECT"),
    ("p", "RFC 9110 định nghĩa HTTP là giao thức request/response vô trạng thái, trong đó client gửi một request line gồm method, target và phiên bản HTTP, tiếp theo là các header và phần thân tùy chọn. Khi nói chuyện trực tiếp với origin server, target thường có dạng đường dẫn tương đối (`GET /index.html HTTP/1.1`) và header `Host` xác định tên miền. Khi nói chuyện với **HTTP proxy không trong suốt**, client gửi target ở dạng **absolute-URI**: `GET http://example.com/index.html HTTP/1.1`. Nhờ URL đầy đủ, proxy biết mình phải kết nối tới host nào thay vì tự phục vụ nội dung."),
    ("p", "Với HTTPS, cách trên không dùng được vì proxy không thể đọc URL đường dẫn bên trong luồng TLS. Thay vào đó, client gửi phương thức `CONNECT` theo mục 9.3.6 của RFC 9110: `CONNECT example.com:443 HTTP/1.1`. Proxy thiết lập một kết nối TCP tới `example.com:443`, trả `200 Connection Established`, rồi từ đó chuyển sang chế độ chuyển tiếp byte hai chiều. Client bắt đầu bắt tay TLS với `example.com` xuyên qua proxy. TLS kết thúc tại client và server đích; proxy chỉ thấy các bản ghi TLS đã mã hoá."),
    ("figure", {"path": "report_assets/fig1_http_proxy.png", "caption": "Hình 1.2. HTTP proxy đọc request khi dùng absolute-URI; với CONNECT, proxy chỉ chuyển byte và TLS vẫn đầu-cuối"}),
    ("callout", ("Vì sao CONNECT không phá vỡ TLS?", "Proxy không nắm khoá phiên TLS của hai đầu. Nó chỉ chuyển các bản ghi TLS từ socket này sang socket kia. Muốn đọc nội dung, proxy phải đứng giữa và tự ký chứng chỉ giả (TLS interception/MITM), khi đó client sẽ kiểm tra chuỗi chứng chỉ và cảnh báo nếu không tin CA của proxy. Trong mô hình của đồ án, agent chỉ giữ vai trò ống dẫn byte, nên tính bí mật của HTTPS vẫn được giữ nguyên giữa máy điều khiển và đích.")),
    ("p", "Một chi tiết thực tế đáng chú ý: `curl -x http://proxy:port https://example.com/` **không** gửi request `GET https://...` cho proxy. Nếu quan sát bằng `tcpdump` hoặc log, ta sẽ thấy trước hết là dòng `CONNECT example.com:443`, sau đó mới đến các gói TLS. Nếu proxy trả lỗi hoặc đóng kết nối ngay sau `CONNECT`, lỗi hiện ra ở giai đoạn bắt tay TLS. Đây là lý do `ProxyHandler` của đồ án xử lý hai phương thức khác nhau: `do_GET` cho `http://` và `do_CONNECT` cho `https://` hoặc bất kỳ cổng TCP nào."),
    ("p", "Cần phân biệt HTTP proxy với SOCKS5 (RFC 1928): SOCKS5 hoạt động ở tầng thấp hơn, không hiểu nội dung HTTP, có thể chuyển tiếp TCP và UDP, và thường được dùng qua `ssh -D`. HTTP proxy có lợi thế là được hầu hết trình duyệt, `curl`, `wget`, `git` hỗ trợ sẵn qua biến môi trường `http_proxy`; nhưng nó chỉ hỗ trợ tốt cho HTTP và TCP qua `CONNECT`, không hỗ trợ UDP trực tiếp."),

    ("h2", "1.4. Reverse tunnel và C2 dạng polling"),
    ("p", "Có hai mô hình phổ biến để duy trì kênh điều khiển qua NAT. Mô hình thứ nhất là **kết nối thường trực** (long-lived connection): agent mở một kết nối TCP/TLS hoặc WebSocket tới server rồi giữ kết nối đó mở; server đẩy lệnh xuống bất cứ lúc nào. Mô hình thứ hai là **polling**: agent định kỳ gửi một request ngắn tới server, server trả lời ngay trong response và có thể kèm theo task hoặc dữ liệu cần gửi xuống. Ưu điểm của polling là đơn giản, dễ đi qua proxy và firewall (vì chỉ là HTTP request bình thường), không cần duy trì trạng thái kết nối phức tạp; nhược điểm là độ trễ tăng theo chu kỳ poll và có lưu lượng nền ngay cả khi không có việc."),
    ("p", "Trong `pivot-stealth`, agent gửi `POST` tới C2 mỗi `IDLE_INTERVAL = 1,0 s` khi không có tunnel, và mỗi `TUNNEL_INTERVAL = 0,02 s` khi đang có ít nhất một tunnel mở. Mỗi POST mang theo bốn loại thông tin: `token` để xác thực, `sid` để định danh phiên agent, `down` là danh sách frame tunnel agent muốn gửi lên, và `result` là kết quả của task trước đó (nếu có). Server trả về `task` mới và `frames` cần chuyển xuống agent. Cách ghép này gọi là **piggyback**: dữ liệu đi theo chiều nào cũng được gửi kèm trong request/response của chiều còn lại, tránh phải mở thêm kết nối."),
    ("p", "Về bản chất, polling là một dạng đồng bộ hoá trạng thái giữa hai phía không tin cậy về thời điểm. Server không thể chủ động gọi agent, nên nó đặt task vào một ô nhớ (`session[\"task\"]`) và chờ agent tới lấy. Khi agent gửi `result`, server đánh thức luồng proxy đang chờ bằng `threading.Event`. Đây là mô hình “hộp thư một ngăn”: mỗi thời điểm chỉ có tối đa một task đang chờ cho mỗi phiên. Giới hạn này đủ cho demo và dễ lý giải, nhưng là điểm cần mở rộng nếu muốn nhiều request song song thực sự."),

    ("h2", "1.5. Đóng khung và multiplexing nhiều luồng TCP"),
    ("p", "Khi một tunnel `CONNECT` được mở, dữ liệu giữa máy điều khiển và đích là một dòng byte không có ranh giới message. Trong khi đó, kênh C2 chỉ truyền được các request/response HTTP rời rạc. Vì vậy hai phía phải tự định nghĩa cách **đóng khung** (framing): chia dòng byte thành các đơn vị có cấu trúc, ghi rõ đơn vị đó thuộc luồng nào (`cid`), thuộc loại gì (`op`: mở, dữ liệu, đóng), và mang bao nhiêu byte. Nếu không có framing, bên nhận không biết một chuỗi byte nhận được thuộc về luồng nào hoặc đã kết thúc chưa."),
    ("p", "`pivot-stealth` chọn cách đóng khung đơn giản: mỗi frame là một object JSON với các trường `cid`, `op`, `host`, `port`, `data`. Vì JSON không biểu diễn trực tiếp chuỗi byte nhị phân, phần dữ liệu được mã hoá base64. Một frame mở tunnel có dạng `{\"cid\": 1, \"op\": \"open\", \"host\": \"example.com\", \"port\": 443}`; frame dữ liệu có dạng `{\"cid\": 1, \"op\": \"data\", \"data\": \"...\"}`; frame đóng có dạng `{\"cid\": 1, \"op\": \"close\"}`. Nhờ `cid`, nhiều tunnel có thể cùng tồn tại và dữ liệu của chúng được xen kẽ trong cùng một chu kỳ poll."),
    ("figure", {"path": "report_assets/fig2_frames.png", "caption": "Hình 1.3. Nhiều luồng TCP được ghép vào một kênh bằng các frame có `cid`; base64 giữ payload nhị phân trong JSON"}),
    ("p", "Có thể hình dung multiplexing như một bưu tá gom thư của nhiều người gửi vào chung một túi hàng. Mỗi phong bì có nhãn `cid` để người nhận phân loại. Cách này tiết kiệm số kết nối C2 nhưng có ba đánh đổi cần phân tích. Thứ nhất, **chi phí mã hoá**: base64 biến 3 byte thành 4 ký tự, làm payload phình khoảng 33% (chính xác là 4/3), chưa kể dấu ngoặc, tên trường và dấu phẩy của JSON. Thứ hai, **head-of-line blocking**: nếu agent chỉ xử lý tuần tự các frame trong một response và một kết nối đích bị chậm, các frame của luồng khác có thể bị trì hoãn. Thứ ba, **thiếu flow control**: chưa có cơ chế báo cho phía gửi biết bên nhận đang đầy bộ đệm; với dữ liệu lớn, bộ nhớ trong `deque` có thể phình lên."),
    ("p", "Một lựa chọn khác là framing nhị phân với độ dài tiền tố: mỗi frame bắt đầu bằng 4 byte độ dài, tiếp theo là header cố định gồm loại frame, `cid`, độ dài payload, rồi payload thô. Cách này tránh base64 và giảm chi phí CPU, rất phù hợp nếu chuyển sang WebSocket hoặc TLS. Tuy nhiên, với mục tiêu học tập và debug bằng mắt thường, JSON + base64 dễ đọc hơn nhiều; báo cáo xem đây là điểm khởi đầu hợp lý và sẽ đề xuất nâng cấp ở Chương 4."),
    ("table", {
        "caption": "Bảng 1.2. So sánh hai cách đóng khung",
        "headers": ["Tiêu chí", "JSON + base64 (hiện tại)", "Khung nhị phân + length prefix (đề xuất)"],
        "widths": [3.4, 6.0, 6.1],
        "rows": [
            ["Kích thước payload", "Phình ~33% do base64 và metadata", "Gần như nguyên bản, overhead cố định ~8–16 byte"],
            ["Khả năng đọc khi debug", "Cao — nhìn log thấy ngay `cid`, `op`", "Thấp — cần công cụ parse hoặc hexdump"],
            ["Chi phí CPU", "Cao hơn (encode/decode base64, parse JSON)", "Thấp"],
            ["Mở rộng nhiều luồng", "Dễ, `cid` trong JSON", "Dễ, `cid` trong header nhị phân"],
            ["Flow control", "Chưa có", "Có thể thêm trường window/RTT"],
            ["Tương thích WebSocket", "Dùng text frame trực tiếp", "Dùng binary frame, hiệu quả hơn"],
        ],
    }),

    ("h2", "1.6. Mô hình mạng mô phỏng trong lab"),
    ("p", "Để chứng minh agent thực sự là bên khởi tạo kết nối và proxy đi qua mạng của agent, đồ án dựng mô hình Docker với hai mạng tách biệt: `srvnet` là mạng nội bộ có server C2/proxy và relay; `clientnet` là mạng có pivot client và các dịch vụ đích giả lập. Mạng `srvnet` được cấu hình `internal` để không có route trực tiếp ra Internet. Relay chuyển tiếp cổng 28081/28443 từ máy điều khiển vào proxy/C2, còn agent trong `clientnet` chỉ có thể gửi kết nối ra ngoài qua relay hoặc tới đích trong cùng mạng client."),
    ("figure", {"path": "report_assets/fig4_docker.png", "caption": "Hình 1.4. Mô hình Docker hai mạng dùng để mô phỏng pivot host nằm sau một phân đoạn mạng riêng"}),
    ("p", "Trong môi trường này, nếu tắt agent thì proxy trả 503 vì không có phiên nào; khi bật agent, traffic `curl -x http://...:28081 https://...` đi từ máy điều khiển tới relay, vào `ProxyHandler`, được đóng thành frame gửi xuống agent, agent mở socket tới đích trong `clientnet` (hoặc ra Internet nếu đích là tên miền công khai), rồi TLS được bắt tay xuyên qua. Ta có thể quan sát bằng `tcpdump` trên hai container để thấy rõ TLS không bị giải mã ở giữa, còn luồng C2 chỉ là các POST JSON."),
    ("p", "Cần lưu ý rằng mô hình Docker không mô phỏng đầy đủ mọi loại NAT (ví dụ CGNAT của nhà mạng di động hay NAT đối xứng nhiều lớp). Tuy nhiên, nó đủ để chứng minh tính chất quan trọng nhất: máy điều khiển không có route trực tiếp tới pivot host, và mọi kết nối đều bắt đầu từ phía agent. Với kết nối thực tế qua 4G/hotspot, IP công cộng của agent có thể thay đổi; kiến trúc polling vẫn hoạt động miễn là agent luôn gọi được tới server điều khiển."),

    ("h2", "1.7. Tổng kết chương"),
    ("p", "Chương 1 đã làm rõ bốn khái niệm nền tảng: NAT/PAT buộc phía sau phải khởi tạo kết nối; HTTP proxy phân biệt hai chế độ absolute-URI và `CONNECT`; C2 polling dùng request ngắn để trao đổi task/kết quả; và multiplexing đóng gói nhiều luồng TCP bằng frame có `cid`. Chương tiếp theo sẽ biến các khái niệm này thành thiết kế cụ thể cho `pivot-stealth`."),

    # ------------------------------------------------------------------ CHƯƠNG 2
    ("pagebreak", None),
    ("h1", "CHƯƠNG 2. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG"),
    ("h2", "2.1. Yêu cầu chức năng và phi chức năng"),
    ("p", "Hệ thống được xây dựng để chạy trong lab với ba vai trò: server điều khiển, agent trên pivot host và máy điều khiển dùng `curl`. Các yêu cầu chức năng chính gồm: (1) agent kết nối được tới C2 và duy trì phiên bằng token + `sid`; (2) proxy HTTP phục vụ được request `http://` và `https://` từ máy điều khiển; (3) HTTPS được chuyển tiếp qua `CONNECT` mà không giải mã; (4) nhiều tunnel TCP cùng lúc được ghép qua frame với `cid`; (5) server chạy được lệnh shell trên agent qua `/exec` và trả về stdout/stderr; (6) agent tự nối lại khi mạng gián đoạn, tự dò server trong LAN khi cấu hình `SERVER_URL=auto`."),
    ("p", "Các yêu cầu phi chức năng gồm: chỉ dùng thư viện chuẩn Python để dễ triển khai; mã nguồn ngắn gọn, dễ đọc trong phạm vi đồ án; chịu được lỗi cơ bản (token sai, agent chưa kết nối, agent khởi động lại giữa chừng); có log rõ ràng để quan sát; và không yêu cầu mở cổng vào trên pivot host. Hệ thống **không** đặt mục tiêu trở thành sản phẩm hoàn chỉnh cho môi trường thực tế: không hỗ trợ nhiều agent đồng thời trên một token, không có TLS cho kênh C2, không có xác thực người dùng ở proxy, không có UDP."),
    ("table", {
        "caption": "Bảng 2.1. Thành phần hệ thống và trách nhiệm",
        "headers": ["Thành phần", "File / cổng", "Trách nhiệm chính"],
        "widths": [3.6, 4.2, 7.7],
        "rows": [
            ["C2 HTTP server", "`server.py` — TCP 18443", "Nhận POST của agent, quản lý session, giao task, trao đổi frame, phục vụ `/exec` và `/discover`"],
            ["HTTP proxy", "`server.py` — TCP 18081", "`do_GET` cho URL http; `do_CONNECT` mở tunnel TCP tới đích"],
            ["Agent", "`agent.py` — không mở cổng", "Polling C2, thực thi task, quản lý socket đích, chuyển frame tunnel"],
            ["Discovery", "`discover.py` — UDP 18444", "Quảng bá tìm server trong LAN, quét TCP dự phòng"],
            ["Rendezvous", "`rendezvous.py`", "Đăng ký IP:port agent qua HTTP cho trường hợp khác LAN"],
            ["Egress proxy", "`egress_proxy.py`", "Proxy HTTP độc lập không cần agent, dùng để so sánh"],
        ],
    }),
    ("h2", "2.2. Kiến trúc tổng thể"),
    ("p", "Kiến trúc gồm hai vùng logic. Vùng điều khiển chạy `server.py`, lắng nghe hai cổng TCP: C2 ở 18443 và proxy ở 18081. Vùng pivot host chạy `agent.py`, chỉ mở kết nối đi ra. Agent không lắng nghe cổng nào; nó không cần IP công khai và không cần port-forward. Máy điều khiển tương tác với server qua proxy 18081 (đối với `curl -x`) hoặc gọi `/exec` trên C2 18443 (đối với thực thi lệnh)."),
    ("figure", {"path": "report_assets/fig2_architecture.png", "caption": "Hình 2.1. Kiến trúc tổng thể của pivot-stealth: một kênh C2 đi ra, nhiều luồng TCP được ghép qua frame"}),
    ("p", "Luồng dữ liệu có thể tóm tắt trong ba câu. (1) Agent gửi `POST` định kỳ tới C2, mang theo `token`, `sid`, các frame `down` và `result` của task trước. (2) Server gắn `task` mới và `frames` cần chuyển xuống vào response. (3) Với mỗi frame `open`, agent mở socket tới đích; với `data`, agent ghi byte vào socket hoặc đọc byte từ socket đưa vào `outbox`; với `close`, agent đóng socket. Máy điều khiển không bao giờ nói chuyện trực tiếp với agent — mọi thứ đi qua bảng phiên của server."),
    ("callout", ("Điểm thú vị: hai chiều nhưng một kết nối", "Agent không mở kết nối thường trực; mỗi chu kỳ là một request HTTP mới. Tuy vậy, về mặt logic, tunnel vẫn là song công vì frame đi lên nằm trong `down` của POST, còn frame đi xuống nằm trong `frames` của response. Kết nối TCP tới đích được giữ mở trên agent giữa các POST, còn “kênh” giữa agent và server chỉ là những request rời rạc được ghép lại bằng `cid`.")),

    ("h2", "2.3. Thiết kế giao thức C2"),
    ("p", "Giao thức C2 dùng JSON trên HTTP POST. Request từ agent có các trường `token`, `sid`, `msg`, `down`, và tùy chọn `result`. Response từ server có `status`, `active_sid`, `buffer_size`, `task`, `frames`. Token được so khớp với tập `VALID_TOKENS` (lấy từ biến môi trường `TOKENS` hoặc `TOKEN`); nếu không hợp lệ server trả 403. `sid` là 8 ký tự đầu của UUID4, sinh mới mỗi lần agent khởi động. Khi server thấy `sid` khác với `sid` đang hoạt động, nó coi như agent vừa khởi động lại: xoá buffer, huỷ task/result cũ, đánh dấu các tunnel cũ là đã đóng và tạo phiên mới. Ngược lại, nếu agent chỉ đổi IP do chuyển mạng nhưng vẫn giữ `sid`, server giữ nguyên session và chỉ cập nhật `last_ip`."),
    ("table", {
        "caption": "Bảng 2.2. Các trường trong giao thức C2",
        "headers": ["Trường", "Hướng", "Ý nghĩa"],
        "widths": [3.2, 3.0, 9.3],
        "rows": [
            ["`token`", "Agent → Server", "Xác thực; sai → HTTP 403, không tạo session"],
            ["`sid`", "Agent → Server", "Định danh phiên agent; đổi khi agent khởi động lại"],
            ["`msg`", "Agent → Server", "Tín hiệu số đếm, lưu vào buffer 200 message gần nhất"],
            ["`down`", "Agent → Server", "Danh sách frame tunnel gửi lên (data/close)"],
            ["`result`", "Agent → Server", "Kết quả task trước: `status`, `content_type`, `body_b64`"],
            ["`task`", "Server → Agent", "Một trong hai dạng: `{id, url}` hoặc `{id, cmd}`"],
            ["`frames`", "Server → Agent", "Frame tunnel gửi xuống: open/data/close"],
            ["`active_sid`", "Server → Agent", "Cho agent biết phiên nào đang được server chấp nhận"],
        ],
    }),
    ("p", "Task có hai loại. Loại `url` yêu cầu agent tải một URL `http://` và trả về nội dung (tối đa 2 MB) cho proxy GET. Loại `cmd` yêu cầu agent chạy lệnh shell bằng `subprocess.run(cmd, shell=True, capture_output=True, timeout=20)` và trả về `stdout + stderr` cùng exit code. Kết quả không được trả ngay trong cùng response mà được giữ trong biến `pending` của agent và gửi kèm ở POST kế tiếp. Cách này giữ mỗi request là một chiều độc lập, dễ retry và dễ quan sát."),
    ("h3", "Đồng bộ hoá phiên"),
    ("p", "Server có hai tầng khoá. `sessions_lock` bảo vệ dictionary `sessions` toàn cục, còn mỗi session có `session[\"lock\"]` riêng để bảo vệ các trường `task`, `result`, `done` và các tunnel con. Khi proxy nhận request, nó lấy session theo `PROXY_TOKEN`, xoá `result`, clear `done`, đặt `task` mới rồi chờ `done.wait(PROXY_TIMEOUT)`. Khi agent gửi `result`, `C2Handler` đặt `session[\"result\"]` và gọi `done.set()`. Nếu hết thời gian chờ, proxy trả 504; nếu agent chưa từng kết nối, proxy trả 503. Việc dùng `Event` thay vì busy-wait giúp luồng proxy ngủ yên cho tới khi có kết quả."),
    ("code", {
        "caption": "Đoạn mã 2.1. Trích `do_POST` của C2: giao task, nhận frame/result, trả frame trong response",
        "lang": "python",
        "text": """token = data.get("token"); sid = data.get("sid")
if token not in VALID_TOKENS:
    self.send_response(403); self.end_headers(); return
with sessions_lock:
    session = get_session(token, sid, client_ip)
    session["buffer"].append(msg); del session["buffer"][:-200]
    active_sid = session["sid"]
    task = take_task(session, sid)
    apply_frames(session, data.get("down"))
    result = data.get("result")
    if result is not None and active_sid == sid:
        session["result"] = result
        session["done"].set()
    frames = collect_frames(session, sid)
response = json.dumps({"status": "ok", "active_sid": active_sid,
                       "buffer_size": len(session["buffer"]),
                       "task": task, "frames": frames}).encode("utf-8")""",
    }),

    ("h2", "2.4. Thiết kế proxy và tunnel CONNECT"),
    ("p", "`ProxyHandler` kế thừa `BaseHTTPRequestHandler`, nên mỗi request được phục vụ trong một luồng riêng nhờ `ThreadingHTTPServer`. Với `do_GET`, handler chỉ chấp nhận URL bắt đầu bằng `http://`; nó đặt task `url` vào session rồi chờ kết quả. Khi agent trả `result`, proxy giải base64, gửi lại status, `Content-Type`, `Content-Length` và body cho `curl`. Vì giới hạn 2 MB nằm ở `agent.fetch`, response lớn hơn sẽ bị cắt; `Connection: close` được gửi để tránh giữ kết nối sai trạng thái."),
    ("p", "Với `do_CONNECT`, proxy tách `host:port` từ `self.path`, cấp một `cid` mới từ `session[\"next_cid\"]`, tạo một object tunnel gồm hai `deque` (`up` và `down`), một `threading.Lock`, và các cờ `open_pending`, `client_closed`, `close_sent`, `agent_closed`. Sau khi ghi `HTTP/1.1 200 Connection Established`, handler chuyển sang vòng lặp byte thô: đọc dữ liệu từ `curl` bỏ vào `up`, lấy dữ liệu từ `down` ghi trả về `curl`. Vòng lặp dùng timeout nhỏ 0,05 s để không bị chặn khi không có dữ liệu; nếu một phía đóng, cờ tương ứng được bật và phía còn lại sẽ đóng theo."),
    ("figure", {"path": "report_assets/fig2_sequence.png", "caption": "Hình 2.2. Tuần tự xử lý một request HTTP và một tunnel HTTPS qua `CONNECT`"}),
    ("p", "Có một chi tiết dễ gây nhầm lẫn: ngay khi gửi `200 Connection Established`, proxy chưa hề mở kết nối tới đích. Kết nối thật sự tới đích chỉ được agent mở khi nó nhận frame `open` trong lần poll kế tiếp. Nếu địa chỉ đích không phân giải được hoặc bị firewall chặn, agent sẽ gửi frame `close`; proxy kết thúc vòng lặp và đóng kết nối với `curl`. Vì vậy, `curl` có thể báo lỗi TLS hoặc “connection reset” thay vì lỗi proxy. Muốn báo lỗi sớm và rõ hơn, cần thêm frame `open_ok`/`open_err` và cho proxy chờ trước khi trả 200 — một hướng nâng cấp đáng làm."),
    ("p", "Về multiplexing, mỗi tunnel có `cid` riêng. `collect_frames` duyệt qua tất cả tunnel đang mở, phát frame `open` nếu `open_pending`, sau đó rút toàn bộ dữ liệu trong `up` thành các frame `data` và cuối cùng là `close` nếu phía client đã đóng. `apply_frames` nhận các frame `down` từ agent và nối dữ liệu vào `down` của tunnel tương ứng. Như vậy một response POST có thể mang frame của nhiều tunnel; agent xử lý từng frame theo thứ tự, nhưng các socket đích được giữ độc lập trong dictionary `socks[cid]`."),

    ("h2", "2.5. Thiết kế agent"),
    ("p", "Agent chạy một vòng lặp vô hạn. Đầu mỗi vòng, nó dùng `select.select([s], [], [], 0)` để kiểm tra từng socket đích xem có dữ liệu trả về không; nếu có, đọc tối đa 16 KB và thêm frame `data` vào `outbox`; nếu socket đóng hoặc lỗi, đóng socket và thêm frame `close`. Tiếp theo, agent dựng payload JSON gồm `outbox`, `token`, `sid`, `msg`, và `pending` (kết quả task cũ nếu có), gửi POST tới `SERVER_URL` với timeout 10 s."),
    ("p", "Khi nhận response, agent cập nhật `outbox = []` (chỉ sau khi gửi thành công), tăng bộ đếm, và xử lý `task` nếu có. Với task `cmd`, agent gọi `subprocess.run` với timeout 20 s; với task `url`, agent gọi `fetch(url)`. Kết quả được đóng gói thành `pending` để gửi ở vòng sau. Sau đó agent duyệt `frames`: `open` tạo kết nối TCP tới `host:port` với timeout 5 s; `data` giải base64 và ghi vào socket; `close` đóng socket. Nếu vừa xử lý task, vòng lặp `continue` ngay để gửi kết quả sớm; nếu không, agent ngủ `TUNNEL_INTERVAL` (0,02 s) khi có tunnel hoặc `IDLE_INTERVAL` (1 s) khi rảnh."),
    ("p", "Agent bỏ qua biến môi trường `http_proxy`/`https_proxy` bằng cách tạo `urllib.request.ProxyHandler({})`, để đảm bảo nó nối trực tiếp tới C2 chứ không bị proxy của hệ điều hành chen vào. Lỗi mạng được bắt qua `URLError`, `socket.timeout`, `ConnectionError`, `OSError`; agent in thông báo và tiếp tục vòng sau. Khi `SERVER_URL=auto`, mỗi lần mất kết nối agent xoá URL cũ để lần sau discovery lại, phù hợp với môi trường lab nơi IP server có thể đổi."),

    ("h2", "2.6. Discovery, rendezvous và các module phụ"),
    ("p", "`discover.py` cung cấp ba hàm chính: `announce` phát gói UDP quảng bá định kỳ để agent biết server ở đâu; `scan` gửi gói dò từ agent; `find` thử UDP trước rồi quét TCP các dải mạng cục bộ với timeout ngắn. Giới hạn của discovery là broadcast không đi qua router, nên chỉ dùng được trong cùng broadcast domain/VLAN. Với mạng khác LAN, `rendezvous.py` cung cấp một điểm hẹn HTTP: agent đăng ký `IP:port` theo token, server lấy về. Cả hai module đều là tiện ích phụ, không nằm trên đường đi bắt buộc của proxy."),
    ("p", "`egress_proxy.py` là một HTTP proxy độc lập, không cần agent, dùng để so sánh hiệu năng và làm phương án dự phòng khi demo. `run.sh` quản lý start/stop/status trên Linux và ghi PID vào `/dev/shm`; `run-win.bat` dùng `pythonw` trên Windows. Các script này giúp việc demo lặp lại dễ dàng, đồng thời minh hoạ cách một tiến trình Python chạy nền và tự khởi động lại khi đăng nhập (Task Scheduler hoặc crontab)."),

    ("h2", "2.7. Bảo mật trong phạm vi lab và các rủi ro thiết kế"),
    ("p", "Trong lab, token tĩnh (`LAPTOP-TOKEN-999`) và proxy không xác thực là chấp nhận được để giảm ma sát khi demo, nhưng báo cáo chỉ rõ đây là điểm yếu nếu triển khai thực tế. Token đi trong URL `/exec?token=...` có thể bị ghi vào log của proxy hoặc lịch sử shell; kênh C2 dùng HTTP thô nên ai quan sát được mạng cũng đọc được task, kết quả và frame. Proxy 18081 không kiểm tra người gọi, nên bất kỳ máy nào trong LAN cũng dùng được. Cách giảm thiểu trong phạm vi môn học: bind proxy/C2 vào loopback hoặc địa chỉ quản trị, dùng firewall lọc IP nguồn, đưa C2 lên HTTPS với chứng chỉ tin cậy, và dùng token ngẫu nhiên đủ dài lưu trong biến môi trường thay vì hard-code."),
    ("p", "Một đánh đổi thú vị khác là giữa tính “trong suốt” và khả năng kiểm soát. Khi agent chỉ chuyển byte thô cho `CONNECT`, nó không thể kiểm tra hostname đích sau khi TLS bắt đầu (ngoại trừ SNI nếu không mã hoá), không thể cache, không thể lọc nội dung. Đổi lại, TLS được bảo toàn đầu-cuối và agent không cần thư viện TLS phức tạp. Nếu muốn kiểm soát chặt hơn, cần chấp nhận hoặc TLS termination (MITM có chứng chỉ nội bộ) hoặc chuyển sang mô hình allowlist theo `host:port` ở frame `open`."),

    ("h2", "2.8. Đánh giá thiết kế"),
    ("p", "Thiết kế đạt được mục tiêu cốt lõi: agent không mở cổng, mọi giao tiếp bắt đầu từ phía sau NAT; HTTPS đi qua proxy mà không bị giải mã; nhiều luồng TCP có thể cùng tồn tại nhờ `cid`; mã nguồn ngắn và dễ đọc. Điểm mạnh lớn nhất là tính minh bạch: một request GET thường chỉ là vài dòng JSON, dễ chèn log, dễ dạy cho người mới học về HTTP proxy. Điểm yếu lớn nhất là mô hình một task/phiên và polling tuần tự: nếu hai request đồng thời cùng chờ một task, request đến sau có thể phải chờ request trước hoàn tất; nếu agent chết giữa chừng, task có thể bị mất và proxy phải dựa vào timeout 504. Các điểm này được phân tích cụ thể ở Chương 4."),

    # ------------------------------------------------------------------ CHƯƠNG 3
    ("pagebreak", None),
    ("h1", "CHƯƠNG 3. CÀI ĐẶT HỆ THỐNG"),
    ("h2", "3.1. Tổ chức mã nguồn"),
    ("p", "Mã nguồn `pivot-stealth` được tổ chức thành các file nhỏ, mỗi file một trách nhiệm. Bảng dưới đây thống kê số dòng thực tế của từng file (không tính dòng trống hoặc ghi chú quá dài). Toàn bộ logic chính nằm trong `server.py` (369 dòng) và `agent.py` (201 dòng); các module phụ hỗ trợ discovery, rendezvous và proxy độc lập."),
    ("table", {
        "caption": "Bảng 3.1. Tổ chức mã nguồn",
        "headers": ["File", "Số dòng", "Trách nhiệm"],
        "widths": [4.3, 2.2, 9.0],
        "rows": [
            ["`server.py`", "369", "C2 HTTP `:18443`, proxy HTTP `:18081`, quản lý session/tunnel, `/exec`, `/discover`"],
            ["`agent.py`", "201", "Vòng lặp polling, xử lý task `url`/`cmd`, mở socket đích, đóng khung frame"],
            ["`discover.py`", "176", "Quảng bá UDP và quét TCP tìm server trong LAN"],
            ["`rendezvous.py`", "172", "Điểm hẹn HTTP đăng ký/lấy địa chỉ agent"],
            ["`egress_proxy.py`", "83", "Proxy HTTP trực tiếp không qua agent (tham chiếu/so sánh)"],
            ["`run.sh`, `run-win.bat`", "—", "Khởi chạy nền, quản lý PID, chạy ẩn trên Windows bằng `pythonw`"],
            ["`demo/`", "—", "Docker Compose hai mạng, relay và script demo"],
        ],
    }),

    ("h2", "3.2. Cài đặt C2 server và quản lý session"),
    ("p", "`server.py` dùng `ThreadingHTTPServer` cho cả C2 và proxy. Mỗi request HTTP đến được xử lý trong một thread mới; nhờ vậy `curl` chậm không chặn các request khác. Tuy nhiên, Python không có GIL-free thread cho CPU-bound; phần lớn thời gian trong hệ thống là chờ mạng nên đa luồng vẫn hiệu quả. Điểm khởi đầu của server là `get_session(token, sid, client_ip)`: nếu token chưa có, tạo dictionary session với các trường `sid`, `last_ip`, `buffer`, `task`, `result`, `done`, `lock`, `tunnels`, `next_cid`. Nếu `sid` khác `sid` cũ, server coi như agent khởi động lại và dọn sạch trạng thái cũ."),
    ("p", "Hàm `take_task` chỉ trả task nếu đúng `sid` đang hoạt động; điều này ngăn agent cũ (còn sót tiến trình) nhận task của phiên mới. `collect_frames` lấy dữ liệu từ các tunnel theo `cid`; `apply_frames` nhận frame từ agent. `C2Handler.do_GET` phục vụ hai endpoint: `/discover?token=...` trả về cổng C2/proxy cho agent hoặc người dùng; `/exec?token=...&cmd=...` gửi task `cmd` và chờ kết quả. Nếu không có session, `/exec` trả 503; nếu hết timeout, trả 504. Mã lỗi 403 dành cho token sai ở POST; 404 cho thiếu token/cmd hoặc đường dẫn không hợp lệ."),
    ("code", {
        "caption": "Đoạn mã 3.1. Quản lý chuyển phiên khi agent khởi động lại hoặc đổi IP",
        "lang": "python",
        "text": """if session["sid"] != sid:
    print(f"[KHỞI ĐỘNG LẠI] sid mới ({sid} != {session['sid']}) -> hủy buffer cũ")
    session["buffer"].clear()
    session["sid"] = sid
    session["task"] = None
    session["result"] = None
    session["done"].set()
    for t in session["tunnels"].values():
        with t["lock"]:
            t["agent_closed"] = True
    session["tunnels"].clear()

if session["last_ip"] != client_ip:
    print(f"[ĐỔI MẠNG] IP thay đổi: {session['last_ip']} -> {client_ip}")
    session["last_ip"] = client_ip""",
    }),
    ("p", "Một chi tiết đáng chú ý là buffer chỉ giữ 200 message gần nhất bằng `deque` và lệnh `del session[\"buffer\"][:-200]` — tránh rò rỉ bộ nhớ nếu agent chạy lâu. Các tunnel cũng được xoá khỏi `session[\"tunnels\"]` sau khi đã gửi frame `close`, tránh giữ socket đã chết. Với đồ án quy mô nhỏ, các biện pháp này đủ để chạy ổn định trong thời gian dài mà không cần cơ sở dữ liệu hay garbage collector đặc biệt."),

    ("h2", "3.3. Cài đặt proxy và vòng lặp tunnel"),
    ("p", "`ProxyHandler.do_GET` kiểm tra `self.path.startswith(\"http://\")`; nếu không phải, trả 400 và nhắc rằng HTTPS phải dùng `CONNECT`. Khi hợp lệ, nó thực hiện tuần tự: lấy session theo `PROXY_TOKEN`; nếu chưa có agent trả 503; xoá kết quả cũ; đặt task `{id, url}`; chờ `done.wait(PROXY_TIMEOUT)`; nếu timeout thì xoá task (nếu vẫn cùng `id`) và trả 504; nếu có kết quả thì giải base64 và trả response. Cơ chế kiểm tra `task[\"id\"]` khi timeout tránh việc proxy cũ xoá nhầm task mới của request khác."),
    ("code", {
        "caption": "Đoạn mã 3.2. `do_CONNECT`: trả 200 rồi chuyển sang chế độ byte thô hai chiều",
        "lang": "python",
        "text": """# ... tạo tunnel t = {host, port, up, down, lock, open_pending, ...}
self.wfile.write(b"HTTP/1.1 200 Connection Established\\r\\n\\r\\n")
self.wfile.flush()
print(f"[PROXY] {self.client_address[0]} CONNECT {host}:{port} -> tunnel #{cid}")
self.connection.settimeout(0.05)
try:
    while True:
        with t["lock"]:
            chunks = list(t["down"]); t["down"].clear()
            closed = t["agent_closed"]
        for c in chunks:
            self.connection.sendall(c)
        if closed:
            break
        try:
            data = self.connection.recv(16384)
        except socket.timeout:
            continue
        except OSError:
            break
        if not data:
            break
        with t["lock"]:
            t["up"].append(data)
finally:
    with t["lock"]:
        t["client_closed"] = True
    self.close_connection = True""",
    }),
    ("p", "Vòng lặp trên là chỗ dễ xảy ra deadlock nếu không cẩn thận. Mọi thao tác đọc/ghi `deque` đều nằm trong `with t[\"lock\"]`; không giữ khoá khi gọi `sendall` hay `recv` để tránh chặn thread khác. Timeout 0,05 s cho phép vòng lặp định kỳ kiểm tra `agent_closed` và thoát khi agent đóng tunnel. Nếu `curl` đóng kết nối, `recv` trả `b\"\"`, vòng lặp thoát và đặt `client_closed = True`; lần poll kế tiếp, `collect_frames` gửi frame `close` xuống agent."),

    ("h2", "3.4. Cài đặt agent và xử lý task"),
    ("p", "Agent sinh `SID = str(uuid.uuid4())[:8]`, khởi tạo `socks = {}`, `outbox = []`, `pending = None`. Trong vòng lặp, agent đọc dữ liệu từ các socket đích bằng `select`. Với mỗi socket, nếu `recv` trả dữ liệu, agent mã hoá base64 và thêm frame `data` vào `outbox`; nếu socket đóng, agent xoá khỏi `socks` và thêm frame `close`. Sau đó agent gửi POST. Response có thể chứa `task` và/hoặc `frames`. Task `cmd` được chạy bằng shell của hệ điều hành (Linux `/bin/sh`, Windows `cmd.exe`), với timeout 20 s; task `url` dùng `urllib.request` với timeout 8 s và giới hạn đọc 2 MB."),
    ("code", {
        "caption": "Đoạn mã 3.3. Vòng lặp chính của agent (lược bỏ phần xử lý task để ngắn gọn)",
        "lang": "python",
        "text": """while True:
    for cid in list(socks):
        s = socks[cid]
        try:
            r, _, _ = select.select([s], [], [], 0)
            if not r:
                continue
            data = s.recv(16384)
        except (BlockingIOError, InterruptedError):
            continue
        except OSError:
            data = b""
        if data:
            outbox.append({"cid": cid, "data": base64.b64encode(data).decode("ascii")})
        else:
            close_sock(socks, cid)
            outbox.append({"cid": cid, "op": "close"})

    payload = {"token": TOKEN, "sid": SID, "msg": f"Tín hiệu số #{counter}", "down": outbox}
    if pending is not None:
        payload["result"], pending = pending, None
    # ... gửi POST, nhận task/frames, mở/ghi/đóng socks[cid] ...
    time.sleep(TUNNEL_INTERVAL if socks else IDLE_INTERVAL)""",
    }),
    ("p", "Có thể thấy rõ hai nhịp thời gian: khi chưa có tunnel, agent ngủ 1 s giữa các lần poll; khi có tunnel, agent ngủ 20 ms để giảm độ trễ tương tác. Đây là một dạng điều chỉnh tần số lấy mẫu theo trạng thái: rẻ khi rảnh, nhanh khi có việc. Tuy nhiên, nếu có nhiều tunnel mở mà không có dữ liệu, agent vẫn gửi POST mỗi 20 ms, tức 50 request/giây — khá lãng phí và dễ gây log noise. Hướng nâng cấp là dùng long-poll hoặc WebSocket để server đẩy frame xuống ngay khi có dữ liệu, thay vì agent phải hỏi liên tục."),

    ("h2", "3.5. Xử lý đa nền tảng và vận hành"),
    ("p", "Trên Linux, agent có thể đặt tên tiến trình bằng `prctl(PR_SET_NAME)` (giới hạn 15 ký tự) hoặc `exec -a`. Trên Windows, `pythonw.exe` giúp chạy không cửa sổ console; `run-win.bat` và Task Scheduler có thể đăng ký tự chạy khi đăng nhập. Báo cáo không đi sâu vào kỹ thuật ẩn tiến trình vì đó không phải trọng tâm của môn Lập trình mạng; các script này được giữ ở mức công cụ demo để người học hiểu cách một tiến trình nền được quản lý. Điều quan trọng về mặt lập trình mạng là agent phải xử lý khác biệt về encoding: trên Windows console thường dùng cp1252/cp1258, nên mã gọi `sys.stdout.reconfigure(encoding=\"utf-8\", errors=\"replace\")` để tránh `UnicodeEncodeError` khi in tiếng Việt."),
    ("p", "Cấu hình được đưa vào biến môi trường để không phải sửa mã khi demo. Bảng dưới đây liệt kê các biến chính. Các giá trị mặc định phù hợp với môi trường lab một máy; khi chạy Docker, đặt `C2_HOST`/`PROXY_HOST` thành `0.0.0.0` trong container và publish cổng ra relay."),
    ("table", {
        "caption": "Bảng 3.2. Biến môi trường chính của server và agent",
        "headers": ["Thành phần", "Biến", "Mặc định", "Ý nghĩa"],
        "widths": [2.4, 3.0, 3.4, 6.7],
        "rows": [
            ["Server", "`TOKENS` / `TOKEN`", "`LAPTOP-TOKEN-999`", "Danh sách token hợp lệ, phân tách bằng dấu phẩy"],
            ["Server", "`PROXY_TOKEN`", "token đầu tiên", "Session mà proxy dùng để gửi task"],
            ["Server", "`C2_PORT`", "18443", "Cổng C2 HTTP"],
            ["Server", "`PROXY_PORT`", "18081", "Cổng HTTP proxy"],
            ["Server", "`PROXY_TIMEOUT`", "15 s", "Thời gian chờ agent trả kết quả GET/exec"],
            ["Agent", "`SERVER_URL`", "http://192.168.1.19:18443/", "Địa chỉ C2; đặt `auto` để discovery"],
            ["Agent", "`TOKEN`", "`LAPTOP-TOKEN-999`", "Token xác thực với server"],
            ["Agent", "`IDLE_INTERVAL`", "1,0 s", "Chu kỳ poll khi không có tunnel"],
            ["Agent", "`TUNNEL_INTERVAL`", "0,02 s", "Chu kỳ poll khi có tunnel mở"],
        ],
    }),

    ("h2", "3.6. Hạn chế kỹ thuật của bản cài đặt hiện tại"),
    ("p", "Bản cài đặt hiện tại được tối ưu cho mục tiêu học tập và demo, nên có một số giới hạn có chủ ý. Thứ nhất, mỗi token chỉ có một session hoạt động; nếu hai agent dùng cùng token, agent sau sẽ “chiếm” phiên và làm agent trước bị coi là phiên cũ. Thứ hai, mỗi session chỉ có một ô `task`, nên hai request proxy đồng thời phải xếp hàng hoặc ghi đè lẫn nhau; thực tế mã dùng khoá `session[\"lock\"]` trong lúc đặt task và chờ, nên request sau chờ request trước xong mới đặt task mới — đúng nhưng làm giảm tính song song. Thứ ba, agent đọc socket đích theo cơ chế polling tuần tự, nên một kết nối chậm có thể làm chậm nhịp gửi frame của các kết nối khác. Thứ tư, C2 HTTP không mã hoá và proxy không xác thực; đây là các điểm cần khắc phục trước khi nghĩ tới triển khai thực tế."),
    ("p", "Ngoài ra, giới hạn 2 MB cho `fetch` và việc cắt body không thông báo cho client biết là điểm dễ gây nhầm lẫn: response lớn hơn sẽ bị trả về thiếu nhưng vẫn mã 200. Với `/exec`, timeout 20 s ở agent và 15 s ở server có thể lệch nhau: nếu lệnh chạy 18 s, server có thể timeout trước khi agent kịp trả kết quả. Báo cáo ghi nhận đây là các chi tiết cần đồng bộ hoá khi nâng cấp (ví dụ dùng cùng một giá trị timeout hoặc thông báo tiến độ)."),

    # ------------------------------------------------------------------ CHƯƠNG 4
    ("pagebreak", None),
    ("h1", "CHƯƠNG 4. MÔ PHỎNG, THỬ NGHIỆM VÀ ĐÁNH GIÁ"),
    ("h2", "4.1. Môi trường và phương pháp đo"),
    ("p", "Có hai mức thử nghiệm. Mức thứ nhất là **loopback** trên cùng một máy Linux (Python 3.12): server C2 chạy ở `127.0.0.1:28443`, proxy ở `127.0.0.1:28081`, agent chạy cùng máy với `SERVER_URL=http://127.0.0.1:28443/`, token `LAPTOP-TOKEN-999`; đích là `http://example.com/` và `https://example.com/`. Cách này cô lập biến mạng LAN, phù hợp để kiểm chứng chức năng và đo độ trễ tương đối. Mức thứ hai là **Docker hai mạng** như Hình 1.4, dùng để chứng minh agent thực sự là bên khởi tạo kết nối và traffic đi qua pivot host."),
    ("p", "Các phép đo dùng `curl -w` với `time_total`, `http_code`, `size_download`; mỗi kịch bản chạy ba lần vào ngày 18/12/2026. Do thời gian phản hồi phụ thuộc vào độ trễ Internet tới `example.com` và nhịp poll 1 s của agent, báo cáo báo cáo cả giá trị nhỏ nhất, trung vị và lớn nhất thay vì chỉ một con số. Khi so sánh với số liệu cũ trong repo (ghi nhận trước đó), cần hiểu rằng điều kiện mạng khác nhau nên chỉ nên so sánh xu hướng, không so tuyệt đối."),
    ("table", {
        "caption": "Bảng 4.1. Môi trường thử nghiệm",
        "headers": ["Hạng mục", "Cấu hình"],
        "widths": [4.0, 11.5],
        "rows": [
            ["Máy chạy thử", "Linux, Python 3.12.3, loopback + Docker"],
            ["Server", "`server.py` — C2 `:28443`, proxy `:28081` (đổi cổng để tránh trùng dịch vụ khác)"],
            ["Agent", "`agent.py` — `SERVER_URL=http://127.0.0.1:28443/`, `IDLE_INTERVAL=1,0`, `TUNNEL_INTERVAL=0,02`"],
            ["Công cụ client", "`curl` với `-x http://127.0.0.1:28081`, timeout 20 s"],
            ["Đích HTTP/HTTPS", "`example.com` (HTTP 80, HTTPS 443), response 577 byte"],
            ["Đo lường", "3 lần/kịch bản; báo cáo min–trung vị–max"],
        ],
    }),

    ("h2", "4.2. Kết quả kiểm thử chức năng"),
    ("p", "Bảng 4.2 tổng hợp các kịch bản kiểm thử. Các kịch bản T1–T5 và T12 được kiểm chứng lại trong lần đo ngày 18/12/2026; các kịch bản còn lại dựa trên mã nguồn, nhật ký demo trong repo và được ghi rõ trạng thái. Cách ghi này giữ tính trung thực: không báo “đã chạy” cho những gì chỉ suy luận từ mã."),
    ("table", {
        "caption": "Bảng 4.2. Kịch bản kiểm thử và kết quả",
        "headers": ["Mã", "Kịch bản", "Kết quả / bằng chứng"],
        "widths": [1.2, 4.8, 9.5],
        "rows": [
            ["T1", "Agent kết nối C2, tạo session", "Quan sát được trong lần chạy local: agent gửi POST, server tạo session; proxy bắt đầu phục vụ được."],
            ["T2", "GET `http://example.com/` qua proxy", "HTTP 200, 577 byte; 3 lần: 0,891 / 1,144 / 1,256 s."],
            ["T3", "HTTPS `https://example.com/` qua CONNECT", "HTTP 200, 577 byte; 3 lần: 1,463 / 1,516 / 0,463 s; `curl` bắt tay TLS thành công xuyên proxy."],
            ["T4", "`/exec?cmd=id; uname -s`", "HTTP 200, trả về `uid=1000(...)`, `Linux` — đúng máy agent; 3 lần gần 1,00 s."],
            ["T5", "Token sai ở `/exec`", "HTTP 404 (do endpoint kiểm tra token không khớp); POST sai token trả 403 theo mã."],
            ["T6", "Chưa có agent", "Proxy trả 503; `/exec` trả 503 trong lần kiểm chứng."],
            ["T7", "Agent không phản hồi", "Theo thiết kế: proxy chờ `PROXY_TIMEOUT` (15 s) rồi trả 504."],
            ["T8", "Mất mạng rồi nối lại", "Theo thiết kế và log demo: agent bắt `URLError`, ngủ 1 s và thử lại; session giữ nguyên nếu `sid` không đổi."],
            ["T9", "Agent khởi động lại", "Theo mã `get_session`: `sid` mới → xoá buffer, huỷ task/result/tunnel cũ, tạo phiên mới."],
            ["T10", "Tự chạy khi đăng nhập", "Script `run-win.bat` / Task Scheduler có trong repo demo; chưa chạy lại trên Windows trong lần đo này."],
            ["T11", "Discovery LAN", "Có `discover.py` với UDP 18444 và quét TCP dự phòng; chưa chạy lại trong lần đo loopback."],
            ["T12", "Hai GET song song", "Cả hai trả 200, 577 byte; thời gian 2,070 s và 0,842 s — request sau phải chờ request trước do mô hình một task."],
        ],
    }),
    ("p", "Kết quả T12 đáng chú ý: hai request đồng thời đều thành công và không mất dữ liệu, nhưng một request kéo dài tới 2,07 s trong khi request kia chỉ 0,84 s. Nguyên nhân là `ProxyHandler.do_GET` giữ khoá phiên trong lúc đặt task và chờ kết quả; request thứ hai chờ request thứ nhất giải phóng khoá. Về tính đúng đắn, đây là hành vi an toàn (không ghi đè task), nhưng về hiệu năng, đây là giới hạn cần thay bằng hàng đợi task có `task_id` và nhiều slot nếu muốn phục vụ đồng thời thực sự."),
    ("figure", {"path": "report_assets/fig4_latency.png", "caption": "Hình 4.1. Thời gian phản hồi đo ngày 18/12/2026 (loopback, 3 lần: min–max); đường đứt là nhịp poll 1,0 s"}),

    ("h2", "4.3. Phân tích độ trễ"),
    ("p", "Hình 4.1 cho thấy cả ba phép đo đều xấp xỉ 1 s, trùng với `IDLE_INTERVAL = 1,0 s`. Với GET http, chuỗi nhân quả gồm: `curl` gửi request tới proxy; proxy đặt task; agent ở giữa hai lần poll (trung bình chờ 0,5 s, tệ nhất 1 s) mới tới lấy task; agent tải URL (thời gian mạng tới `example.com`); agent gửi kết quả ở POST kế tiếp (nếu có tunnel thì 20 ms, nếu không thì có thể tới 1 s nữa); proxy trả response. Vì vậy con số ~1 s là hợp lý, thậm chí có thể tới ~2 s nếu task đến ngay sau một lần poll và kết quả phải chờ thêm một nhịp idle nữa."),
    ("p", "Với HTTPS CONNECT, thời gian tăng thêm do hai yếu tố: (a) trước khi có tunnel, `curl` phải gửi `CONNECT` và chờ proxy trả `200`; (b) sau đó TLS bắt tay với đích qua tunnel, thường tốn thêm 1–2 RTT tới `example.com`. Trong lần đo thứ ba HTTPS nhanh bất thường (0,463 s), có thể do kết nối TLS hoặc cache DNS/mạng thuận lợi; đây là lý do báo cáo dùng trung vị thay vì chỉ nhìn giá trị nhỏ nhất. Với `/exec`, lệnh `printf ok` chạy rất nhanh nên thời gian chủ yếu là chờ nhịp poll, do đó ~0,995 s là phù hợp."),
    ("callout", ("Nghịch lý “1 giây”", "Một hệ thống được thiết kế để giảm độ trễ (dùng tunnel khi có việc) lại có độ trễ ngẫu nhiên do lúc rảnh agent ngủ 1 giây. Nếu muốn giảm độ trễ phản hồi mà vẫn giữ polling, có thể (a) giảm `IDLE_INTERVAL` xuống 0,2 s nhưng tăng traffic nền; (b) dùng long-poll: server giữ request tối đa 20–30 s và trả ngay khi có task; hoặc (c) chuyển sang WebSocket để kênh luôn mở. Đây chính là ranh giới giữa thiết kế đơn giản và thiết kế hiệu quả.")),

    ("h2", "4.4. So sánh với các phương án khác"),
    ("p", "Bảng 4.3 so sánh `pivot-stealth` với ba phương án: proxy trực tiếp (`egress_proxy.py`), SOCKS5 qua SSH (`ssh -D`), và tunnel P2P hiện đại kiểu iroh (một dự án khác cùng tác giả). Tiêu chí quan trọng nhất không phải “cái nào nhanh nhất” mà là “cái nào phù hợp với bài toán nào”: proxy trực tiếp cần máy có IP công khai; SSH SOCKS cần truy cập SSH được vào pivot; iroh P2P cần UDP và có thể fallback relay; HTTP tunnel của đồ án chỉ cần agent gọi ra ngoài được, đổi lại độ trễ và bảo mật còn đơn giản."),
    ("table", {
        "caption": "Bảng 4.3. So sánh các phương án pivot/tunnel",
        "headers": ["Tiêu chí", "Egress proxy trực tiếp", "SOCKS5 qua SSH", "Pivot-stealth HTTP", "P2P tunnel (tham chiếu)"],
        "widths": [2.9, 3.0, 3.0, 3.5, 3.1],
        "rows": [
            ["Agent sau NAT", "Không", "Không (thường cần SSH vào)", "Có", "Có"],
            ["Cần IP công khai", "Có (máy proxy)", "Có (SSH server)", "Có (server điều khiển)", "Không bắt buộc"],
            ["Giao thức", "HTTP/HTTPS", "TCP/UDP qua SOCKS5", "HTTP + CONNECT", "P2P (QUIC/UDP)"],
            ["Mã hoá kênh điều khiển", "TLS nếu cấu hình", "Có (SSH)", "HTTP thô (bản lab)", "Có"],
            ["Hỗ trợ UDP", "Không", "Có", "Không", "Có thể tuỳ giao thức"],
            ["Độ phức tạp", "Thấp", "Thấp", "Trung bình", "Cao"],
        ],
    }),
    ("p", "Về hiệu năng, HTTP tunnel chịu độ trễ polling nên không phù hợp cho tương tác thời gian thực như SSH hay remote desktop nếu giữ `IDLE_INTERVAL = 1 s`. Tuy nhiên với `TUNNEL_INTERVAL = 20 ms`, khi tunnel đã mở, trải nghiệm với `curl` hoặc duyệt web chấp nhận được. Với file lớn, chi phí base64 và việc chia nhỏ 16 KB mỗi frame làm tăng overhead; throughput sẽ giảm. Nếu cần tốc độ cao, nên dùng WebSocket + khung nhị phân + flow control, hoặc chuyển sang QUIC/HTTP2/3."),

    ("h2", "4.5. Những điểm thú vị rút ra từ mô phỏng"),
    ("numbered", [
        "**TCP trong HTTP giống “tàu điện ngầm chứa nhiều xe buýt”**: một TCP connection giữa agent và server chỉ là đường ray; mỗi tunnel `CONNECT` là một đoàn tàu riêng được gắn nhãn `cid`; các frame dữ liệu là hành khách. Nếu không có nhãn, hành khách của các đoàn sẽ trộn lẫn.",
        "**HTTPS không bị “nhìn thấy” ở giữa**: khi chạy `tcpdump` trên agent, ta thấy byte TLS nhưng không thấy URL hay nội dung; trong khi trên kênh C2, ta thấy rõ JSON `open` với `host` và `port`. Nghĩa là metadata (đích nào, cổng nào, lúc nào) vẫn lộ qua kênh C2, còn nội dung HTTPS được bảo vệ đầu-cuối.",
        "**Một chữ `sid` quyết định tính đúng đắn**: nếu agent khởi động lại nhưng server không đổi `sid`, task cũ có thể bị giao cho tiến trình mới hoặc tunnel cũ bị treo. Việc sinh UUID mới cho mỗi lần chạy là cách đơn giản để vô hiệu hoá trạng thái cũ.",
        "**Khoá theo phiên là con dao hai lưỡi**: nó bảo vệ `task`/`result` khỏi ghi đè, nhưng biến hai request song song thành tuần tự. Muốn vừa đúng vừa nhanh, cần hàng đợi task có `task_id` thay vì một ô nhớ duy nhất.",
        "**Polling 1 s không phải “lỗi” mà là đánh đổi**: hệ thống đổi độ trễ lấy sự đơn giản và khả năng đi xuyên NAT/proxy. Khi cần độ trễ thấp hơn, long-poll hoặc WebSocket là bước tiến tự nhiên, nhưng cũng kéo theo yêu cầu quản lý kết nối, reconnect và heartbeat.",
        "**Docker hai mạng giúp “thấy” NAT**: thay vì tin vào lý thuyết, ta tắt agent và thấy proxy trả 503; bật agent mới thấy traffic chảy. Đây là cách kiểm chứng trực quan rằng không có kết nối đi vào pivot host.",
    ]),

    ("h2", "4.6. Hạn chế và hướng phát triển"),
    ("p", "Các hạn chế đã phân tích ở Chương 3 và mục 4.3 có thể được giải quyết theo lộ trình sau. Giai đoạn 1: thay kênh C2 HTTP bằng HTTPS hoặc WebSocket Secure (WSS) có xác thực token/mTLS; mã hoá kênh điều khiển và kiểm tra chứng chỉ. Giai đoạn 2: chuyển framing sang nhị phân có độ dài tiền tố, thêm trường `flags`, `seq`, `ack` và cửa sổ flow control; giảm overhead base64 và tránh head-of-line blocking. Giai đoạn 3: dùng long-poll hoặc WebSocket để server đẩy frame ngay lập tức; thêm heartbeat và tự động reconnect với backoff. Giai đoạn 4: hỗ trợ nhiều agent theo `token → session` riêng, hàng đợi task nhiều slot, giới hạn kích thước frame và timeout thống nhất giữa server/agent."),
    ("p", "Một hướng khác đáng thử là dùng HTTP/2 hoặc HTTP/3: HTTP/2 có sẵn multiplexing nhiều stream trên một kết nối, flow control theo stream và header compression; HTTP/3 dùng QUIC, tránh head-of-line blocking ở tầng TCP và hỗ trợ migration khi IP thay đổi. Tất nhiên, những công nghệ này làm mất đi tính “nhìn thấy từng request JSON” vốn có của bản lab, nên phù hợp cho phiên bản sản phẩm hơn là phiên bản giảng dạy."),

    ("h2", "4.7. Kết luận chương"),
    ("p", "Thực nghiệm cho thấy nguyên mẫu hoạt động đúng ở các chức năng cốt lõi: agent sau NAT nhận task qua polling, proxy phục vụ được cả HTTP và HTTPS, nhiều tunnel có thể cùng mở, `/exec` trả về đúng kết quả trên pivot host, và các lỗi cơ bản (token sai, thiếu agent) được xử lý bằng mã trạng thái phù hợp. Độ trễ phản hồi ~1 s phản ánh đúng nhịp poll; khả năng chạy song song còn hạn chế do mô hình một task; và bảo mật kênh C2 chưa có. Đây là các điểm được chuyển thành yêu cầu cho phiên bản nâng cấp."),

    # ------------------------------------------------------------------ KẾT LUẬN
    ("pagebreak", None),
    ("h1", "KẾT LUẬN"),
    ("p", "Đồ án đã nghiên cứu và mô phỏng kỹ thuật network pivoting qua đường hầm HTTP/HTTPS trong kịch bản di chuyển ngang, với sản phẩm là nguyên mẫu `pivot-stealth` viết bằng Python thuần. Về lý thuyết, báo cáo đã hệ thống hoá cơ chế NAT/PAT, ngữ nghĩa HTTP proxy (absolute-URI và `CONNECT`), mô hình C2 polling, và bài toán đóng khung/multiplexing nhiều luồng TCP. Về thực hành, hệ thống đã được cài đặt, kiểm chứng và đo đạc: agent sau NAT kết nối ra server, proxy phục vụ HTTP/HTTPS, tunnel `CONNECT` giữ nguyên TLS đầu-cuối, nhiều tunnel được ghép bằng `cid`, và `/exec` thực thi lệnh trên pivot host."),
    ("p", "Những hạn chế chính gồm: kênh C2 chưa mã hoá, proxy chưa xác thực, mô hình một task/phiên làm giảm tính song song, độ trễ phụ thuộc nhịp poll 1 s, và chưa có flow control cho dữ liệu lớn. Các hướng phát triển tự nhiên là nâng lên WSS/HTTPS, dùng khung nhị phân có length prefix và cửa sổ flow control, hỗ trợ nhiều agent, long-poll/streaming để giảm độ trễ, và mô phỏng thêm các kịch bản NAT đối xứng, mất mạng kéo dài, hoặc nhiều chặng pivot."),
    ("p", "Giá trị lớn nhất của đồ án nằm ở việc biến những khái niệm tưởng như khô khan — NAT, HTTP CONNECT, TCP handshake, polling, mutex — thành một hệ thống chạy được, quan sát được bằng log và bằng `tcpdump`. Người học có thể thay đổi từng tham số (`IDLE_INTERVAL`, `PROXY_TIMEOUT`, kích thước frame) và quan sát ngay ảnh hưởng của chúng, đó là cách học Lập trình mạng hiệu quả và thú vị."),

    # ------------------------------------------------------------------ TÀI LIỆU THAM KHẢO
    ("pagebreak", None),
    ("h1", "TÀI LIỆU THAM KHẢO"),
    ("refs", [
        "R. Fielding, M. Nottingham, J. Reschke (eds.), RFC 9110 — HTTP Semantics, IETF, 2022. Mục 9.3.6: CONNECT.",
        "W. Eddy (ed.), RFC 9293 — Transmission Control Protocol (TCP), IETF, 2022.",
        "P. Srisuresh, K. Egevang, RFC 3022 — Traditional IP Network Address Translator (Traditional NAT), IETF, 2001.",
        "M. Leech, M. Ganis, Y. Lee, R. Kuris, D. Koblas, L. Jones, RFC 1928 — SOCKS Protocol Version 5, IETF, 1996.",
        "E. Rescorla, RFC 8446 — The Transport Layer Security (TLS) Protocol Version 1.3, IETF, 2018.",
        "I. Fette, A. Melnikov, RFC 6455 — The WebSocket Protocol, IETF, 2011.",
        "A. S. Tanenbaum, D. J. Wetherall, Computer Networks, 5th ed., Pearson, 2011.",
        "J. F. Kurose, K. W. Ross, Computer Networking: A Top-Down Approach, 8th ed., Pearson, 2021.",
        "Python Software Foundation, Python 3.12 Documentation: http.server, urllib.request, socket, select, subprocess, threading, ctypes.",
        "Docker Documentation, Networking overview — bridge, internal network, port publishing.",
        "MITRE ATT&CK, T1090 — Proxy, T1572 — Protocol Tunneling, T1071.001 — Application Layer Protocol: Web Protocols.",
        "D. Berners-Lee, L. Masinter, RFC 3986 — Uniform Resource Identifier (URI): Generic Syntax, IETF, 2005.",
        "D. Cooper, S. Santesson, S. Farrell, S. Boeyen, R. Housley, W. Polk, RFC 5280 — Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile, IETF, 2008.",
        "Tài liệu mã nguồn đồ án: `README.md`, `HUONG_DAN.md`, `KICH_BAN_DEMO.md`, `BAO_CAO.md` và thư mục `reference-http-tunnel/` trong repository.",
    ]),

    # ------------------------------------------------------------------ PHỤ LỤC
    ("pagebreak", None),
    ("h1", "PHỤ LỤC A. HƯỚNG DẪN CHẠY NHANH"),
    ("p", "Yêu cầu: Python 3.10 trở lên (bản đo dùng Python 3.12), `curl`. Không cần cài thêm thư viện Python cho `pivot-stealth`. Các lệnh dưới đây chạy từ thư mục `reference-http-tunnel/`. Trong môi trường Docker, thay `127.0.0.1` bằng địa chỉ IP của máy chạy server và dùng cổng relay tương ứng."),
    ("code", {
        "caption": "Phụ lục A.1. Chạy server, agent và kiểm thử nhanh",
        "lang": "bash",
        "text": """# 1) Chạy server C2 + proxy (terminal 1)
C2_HOST=127.0.0.1 PROXY_HOST=127.0.0.1 C2_PORT=18443 PROXY_PORT=18081 \\
  python3 server.py

# 2) Chạy agent (terminal 2) — trỏ về đúng IP server
SERVER_URL=http://127.0.0.1:18443/ TOKEN=LAPTOP-TOKEN-999 \\
  python3 agent.py

# 3) Kiểm thử proxy HTTP và HTTPS
curl -x http://127.0.0.1:18081 http://example.com/ -o /dev/null \\
     -w 'HTTP %{http_code} %{size_download} byte %{time_total}s\\n'
curl -x http://127.0.0.1:18081 https://example.com/ -o /dev/null \\
     -w 'HTTPS %{http_code} %{size_download} byte %{time_total}s\\n'

# 4) Thực thi lệnh trên pivot host
curl -s -G 'http://127.0.0.1:18443/exec' \\
     --data-urlencode 'token=LAPTOP-TOKEN-999' \\
     --data-urlencode 'cmd=id; uname -s'

# 5) Token sai phải bị từ chối
curl -s -o /dev/null -w '%{http_code}\\n' \\
     'http://127.0.0.1:18443/exec?token=SAI&cmd=id'""",
    }),
    ("p", "Lưu ý: nếu chạy trong Docker, `server.py` lắng nghe trên `0.0.0.0` trong container, relay publish cổng 28081/28443 ra host; agent đặt `SERVER_URL=http://relay:18443/` hoặc IP tương ứng. Khi tắt agent, proxy phải trả 503; khi bật lại, agent tự tạo phiên mới."),

    ("h1", "PHỤ LỤC B. BẢNG MÃ LỖI VÀ TÌNH HUỐNG"),
    ("table", {
        "caption": "Bảng B.1. Các mã trạng thái thường gặp",
        "headers": ["Mã", "Nơi trả về", "Nguyên nhân / cách xử lý"],
        "widths": [1.6, 4.3, 9.6],
        "rows": [
            ["400", "Proxy / C2", "Request không đúng định dạng, thiếu `host:port` ở CONNECT, JSON lỗi"],
            ["403", "C2 POST", "Token không nằm trong `VALID_TOKENS`; kiểm tra `TOKEN` hai phía"],
            ["404", "C2 GET", "Thiếu token/cmd hoặc đường dẫn lạ; kiểm tra query"],
            ["503", "Proxy / `/exec`", "Chưa có agent kết nối hoặc chưa tạo session; bật agent và chờ một nhịp poll"],
            ["504", "Proxy / `/exec`", "Hết `PROXY_TIMEOUT` mà agent chưa trả kết quả; kiểm tra mạng hoặc tăng timeout"],
            ["502", "Proxy GET", "Agent khởi động lại giữa chừng hoặc fetch URL thất bại"],
        ],
    }),

    ("h1", "PHỤ LỤC C. CÂU HỎI BẢO VỆ DỰ KIẾN"),
    ("p", "Phần này gợi ý các câu hỏi thường gặp khi bảo vệ đồ án và hướng trả lời ngắn gọn, giúp người trình bày nắm chắc các điểm kỹ thuật cốt lõi."),
    ("table", {
        "caption": "Bảng C.1. Câu hỏi và hướng trả lời",
        "headers": ["Câu hỏi", "Hướng trả lời"],
        "widths": [6.0, 9.5],
        "rows": [
            ["Vì sao phải dùng polling thay vì server gọi thẳng vào agent?", "Vì agent nằm sau NAT, không có IP công khai và không có mục NAT cho kết nối đi vào; agent phải là bên khởi tạo kết nối ra ngoài."],
            ["Vì sao HTTPS phải dùng CONNECT mà không dùng GET absolute-URI?", "URL và header của HTTPS nằm trong TLS nên proxy không đọc được; CONNECT tạo tunnel TCP trong suốt để client và server đích tự bắt tay TLS."],
            ["Agent có đọc được nội dung HTTPS không?", "Không. Agent chỉ chuyển byte giữa socket đích và frame; TLS kết thúc ở máy điều khiển và server đích. Agent chỉ thấy metadata `host:port` khi nhận frame `open`."],
            ["Base64 làm tăng bao nhiêu dữ liệu?", "Khoảng 33% (4/3) cho payload; cộng thêm overhead JSON. Có thể giảm bằng khung nhị phân độ dài tiền tố."],
            ["Vì sao độ trễ khoảng 1 giây?", "Do agent ngủ `IDLE_INTERVAL = 1,0 s` khi không có tunnel; task đến sau lần poll và kết quả có thể chờ thêm một nhịp nữa. Khi có tunnel, chu kỳ còn 20 ms."],
            ["Điều gì xảy ra khi agent khởi động lại?", "Agent sinh `sid` mới; server xoá buffer, huỷ task/result/tunnel cũ và tạo phiên mới để tránh giao nhầm việc cho tiến trình cũ."],
            ["Vì sao hai request song song chậm?", "Mô hình một ô `task` mỗi phiên và khoá `session[\"lock\"]` làm request sau chờ request trước; hướng nâng cấp là hàng đợi task có `task_id`."],
            ["Làm sao biết agent thực sự dùng mạng của pivot host?", "Dùng Docker hai mạng, kiểm tra IP công cộng trả về khi curl qua proxy, hoặc xem `/exec` trả về hostname/UID của agent; TLS được bắt tay từ phía agent."],
        ],
    }),

    ("h1", "PHỤ LỤC D. DANH MỤC MÃ NGUỒN THAM CHIẾU"),
    ("p", "Mã nguồn đầy đủ được lưu trong thư mục `reference-http-tunnel/` của repository, gồm `server.py`, `agent.py`, `discover.py`, `rendezvous.py`, `egress_proxy.py`, `run.sh`, `run-win.bat`, thư mục `demo/` và tài liệu hướng dẫn. Báo cáo không in toàn bộ mã nguồn để tránh lặp lại; các đoạn trích trong Chương 2 và Chương 3 được lấy trực tiếp từ phiên bản này."),
    ("p", "Repository công khai: " + REPO_URL),
]
