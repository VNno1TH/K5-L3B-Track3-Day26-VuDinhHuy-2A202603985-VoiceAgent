# Knowledge base — Voice Agent hỏi đáp (lab Day 26)

Nguồn: FAQ mẫu của lab, README.md, docs/01-framework-choice.md, docs/02-tuning.md trong repo.
Mỗi mục bắt đầu bằng "## Câu hỏi". Heading chứa cả tên tiếng Anh lẫn cách gọi tiếng Việt
để tìm kiếm khớp với câu STT nghe được.

## Voice agent hay trợ lý giọng nói là gì?
Voice agent là hệ thống trò chuyện bằng giọng nói: nghe người dùng nói, hiểu ý định, có thể gọi công cụ để lấy thông tin, rồi trả lời lại bằng giọng nói theo thời gian thực.

## Pipeline cascade STT LLM TTS ba bước nối tiếp hoạt động như thế nào?
Pipeline cascade gồm ba bước nối tiếp. Speech-to-Text chuyển giọng nói thành văn bản, mô hình ngôn ngữ LLM đọc văn bản và tạo câu trả lời, sau đó Text-to-Speech đọc câu trả lời thành giọng nói. Ưu điểm là dễ thay từng thành phần và dễ debug.

## Speech-to-Text STT nhận dạng giọng nói là gì?
Speech-to-Text, hay nhận dạng giọng nói, là mô hình chuyển âm thanh thành văn bản. Ví dụ Whisper, GPT-4o Transcribe hoặc Deepgram Nova. Chất lượng STT ảnh hưởng trực tiếp tới việc agent hiểu đúng câu hỏi.

## Text-to-Speech TTS tổng hợp giọng nói, đọc chữ thành tiếng là gì?
Text-to-Speech là mô hình tổng hợp giọng nói từ văn bản. Có thể chỉnh giọng đọc, tốc độ và phong cách. TTS dạng streaming giúp phát âm thanh ngay khi có câu đầu tiên, giảm thời gian chờ.

## VAD phát hiện giọng nói là gì?
VAD, viết tắt của Voice Activity Detection, xác định lúc nào người dùng đang nói và lúc nào im lặng. Dự án này dùng Silero VAD. Tham số stop secs quyết định im lặng bao lâu thì coi là người dùng đã nói xong.

## Độ trễ latency trong voice agent là gì?
Độ trễ là khoảng thời gian từ lúc người dùng ngừng nói đến lúc nghe được âm thanh đầu tiên của bot. Hội thoại tự nhiên cần độ trễ dưới khoảng một giây. Độ trễ gồm thời gian chờ VAD, STT, thời gian ra token đầu tiên của LLM và thời gian ra âm thanh đầu tiên của TTS.

## Làm sao để giảm độ trễ cho bot trả lời nhanh hơn?
Có thể giảm stop secs của VAD, chọn model LLM nhỏ và nhanh, giới hạn số token trả lời, dùng TTS streaming và đặt server gần người dùng. Đổi lại, stop secs quá nhỏ sẽ dễ cắt ngang khi người dùng ngập ngừng.

## Barge-in hay ngắt lời bot là gì?
Barge-in là khả năng người dùng nói chen ngang khi bot đang nói. Khi phát hiện người dùng nói, bot dừng phát âm thanh và lắng nghe câu mới. Trong dự án này bật tắt bằng biến ALLOW INTERRUPTIONS.

## Nên bật hay tắt ALLOW INTERRUPTIONS cho phép ngắt lời?
Bật thì người dùng nói chen là bot dừng ngay, nhưng nên dùng tai nghe vì bot có thể nghe tiếng loa của chính nó và tự ngắt. Tắt thì micro bị bỏ qua trong lúc bot nói, ổn định hơn ở môi trường ồn nhưng kém tự nhiên hơn.

## Function calling gọi công cụ giúp gì cho voice agent?
Function calling cho phép LLM gọi công cụ như tra cứu tài liệu, kiểm tra đơn hàng hay đặt lịch. Nhờ vậy câu trả lời dựa trên dữ liệu thật thay vì mô hình tự đoán, giảm hiện tượng bịa thông tin.

## Tool search knowledge tra cứu tài liệu hoạt động thế nào?
Với mọi câu hỏi về kiến thức, agent phải gọi tool search knowledge trước khi trả lời và chỉ dùng thông tin tool trả về. Tool tìm trong file knowledge faq.md bằng từ khoá đã bỏ dấu tiếng Việt. Nếu không có mục nào đủ điểm, tool trả về found bằng false và agent xin lỗi vì chưa có thông tin.

## Pipecat là gì?
Pipecat là framework mã nguồn mở bằng Python để xây dựng voice agent thời gian thực. Pipecat ghép các thành phần như transport, STT, LLM, TTS thành một pipeline và hỗ trợ nhiều nhà cung cấp dịch vụ khác nhau.

## Vì sao lab chọn Pipecat thay vì LiveKit, FastRTC hay OpenAI Realtime?
Pipecat chạy local nhanh với giao diện WebRTC sẵn ở cổng 7860, chỉ cần một OpenAI key, hỗ trợ tiếng Việt và đổi provider bằng một dòng. LiveKit cần thêm server và token nên cài lâu hơn. FastRTC còn ở phiên bản 0.0 và giọng local chủ yếu tiếng Anh. OpenAI Realtime khoá vào một nhà cung cấp và không thấy rõ từng bước STT, LLM, TTS nên khó học và khó debug.

## Frame, processor và pipeline trong Pipecat là gì?
Frame là đơn vị dữ liệu chạy trong pipeline, như âm thanh, văn bản hay lệnh ngắt. Processor hay service như STT, LLM, TTS nhận frame và phát frame. Pipeline là danh sách processor theo thứ tự, định nghĩa trong file bot.py.

## Transport WebRTC trong Pipecat là gì?
Transport đưa âm thanh vào và ra pipeline. Lab dùng SmallWebRTC kết nối trực tiếp, không cần server trung gian. Muốn gọi điện thoại hoặc phòng họp thì đổi transport và giữ nguyên phần còn lại.

## Tham số VAD STOP SECS nên đặt bao nhiêu?
VAD STOP SECS là số giây im lặng trước khi Pipecat kiểm tra người dùng đã nói xong chưa. Mặc định 0.2 giây là giá trị Pipecat khuyến nghị. Giá trị nhỏ phản hồi nhanh nhưng dễ cắt lời, giá trị lớn như 0.6 hoặc 1 giây chậm hơn nhưng tự nhiên hơn khi người dùng ngập ngừng.

## Chọn model LLM và LLM MAX TOKENS thế nào?
Model nhỏ như gpt 4.1 mini ra token đầu nhanh hơn model lớn như gpt 4.1. LLM MAX TOKENS giới hạn độ dài câu trả lời: câu trả lời dài thì bot nói lâu và tốn tiền hơn, nên có thể thử 150 hoặc 300.

## Nhiệt độ LLM TEMPERATURE ảnh hưởng gì?
Temperature thấp từ 0 đến 0.3 giúp câu trả lời bám tài liệu và ổn định. Temperature cao thì tự nhiên hơn nhưng dễ sáng tác, tức là dễ bịa thông tin.

## KB MIN SCORE và KB TOP K là gì?
KB MIN SCORE là điểm tối thiểu từ 0 đến 1 để coi là tìm thấy mục liên quan. Đặt cao thì từ chối nhiều hơn và an toàn hơn, đặt thấp thì trả lời được nhiều hơn nhưng dễ lấy nhầm mục. KB TOP K là số kết quả trả về, nhiều kết quả thì prompt dài hơn và chậm hơn một chút.

## Chỉnh giọng đọc và tốc độ nói TTS VOICE, TTS SPEED thế nào?
TTS VOICE chọn giọng, với OpenAI có marin, cedar, alloy, coral, sage. TTS SPEED từ 0.25 đến 1.5, tiếng Việt nghe dễ ở khoảng 0.9 đến 1.1. TTS INSTRUCTIONS mô tả cách đọc, ví dụ giọng miền Nam vui vẻ hoặc đọc chậm rõ ràng.

## TTFB là gì và đo độ trễ ở đâu?
TTFB là time to first byte, thời gian từ lúc một dịch vụ nhận đầu vào đến lúc trả ra byte đầu tiên. Khi chạy voice agent run, log terminal in dòng TTFB cho STT, LLM và TTS nhờ bật enable metrics, dùng để điền bảng latency.

## Cấu hình dùng provider khác như Anthropic, Deepgram, Cartesia thế nào?
Chỉ cần sửa file env. Dùng Anthropic làm LLM thì đặt LLM PROVIDER bằng anthropic và ANTHROPIC API KEY. Dùng Deepgram cho STT thì đặt STT PROVIDER bằng deepgram, model nova 3 và DEEPGRAM API KEY. Dùng Cartesia cho TTS thì đặt TTS PROVIDER bằng cartesia và voice id dạng UUID. Endpoint tương thích OpenAI phải hỗ trợ function calling.

## Transcript hội thoại được lưu ở đâu?
Transcript mỗi phiên được ghi tại thư mục logs, file transcript kèm mã phiên với đuôi jsonl. Mỗi dòng ghi vai trò người dùng hoặc trợ lý, nội dung câu nói và bot có bị ngắt lời hay không.
