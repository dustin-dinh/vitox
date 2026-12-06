# BRAINSTORM CHI TIẾT ĐỒ ÁN XỬ LÝ NGÔN NGỮ TỰ NHIÊN — CS221

**Đề tài: Xây dựng hệ thống phát hiện, đánh giá mức độ và giải thích nội dung độc hại trong nội dung tiếng Việt trên mạng xã hội**

**Tính chất tài liệu:** Phân tích ý tưởng và thiết kế nghiên cứu trước triển khai, phiên bản 2.0 — 03/12/2026. Tên đề tài được giữ nguyên theo quyết định đã thống nhất. Tài liệu không đề cập phân công nhân sự, lịch thực hiện hay thiết kế giao diện chi tiết. Các giả thuyết, ngưỡng, thông số và ví dụ kết quả là đề xuất, không phải kết quả đã thực nghiệm.

## Mục lục

1. [Căn cứ môn học và tiêu chí đánh giá](#1-căn-cứ-môn-học-và-tiêu-chí-đánh-giá)
2. [Bài toán và phạm vi](#2-bài-toán-và-phạm-vi)
3. [Câu hỏi nghiên cứu và đóng góp dự kiến](#3-câu-hỏi-nghiên-cứu-và-đóng-góp-dự-kiến)
4. [Ngữ liệu và quy trình gán nhãn](#4-ngữ-liệu-và-quy-trình-gán-nhãn)
5. [Kiến trúc hệ thống](#5-kiến-trúc-hệ-thống)
6. [Tiền xử lý tiếng Việt](#6-tiền-xử-lý-tiếng-việt)
7. [Biểu diễn ngữ nghĩa vector](#7-biểu-diễn-ngữ-nghĩa-vector)
8. [Mô hình ngôn ngữ](#8-mô-hình-ngôn-ngữ)
9. [Phân loại và phân tích ý kiến](#9-phân-loại-và-phân-tích-ý-kiến)
10. [Gán nhãn chuỗi và xác định đoạn độc hại](#10-gán-nhãn-chuỗi-và-xác-định-đoạn-độc-hại)
11. [Phân tích cú pháp](#11-phân-tích-cú-pháp)
12. [Đánh giá mức độ độc hại](#12-đánh-giá-mức-độ-độc-hại)
13. [Giải thích kết quả](#13-giải-thích-kết-quả)
14. [Tổng hợp kết quả và đặc tả đầu ra](#14-tổng-hợp-kết-quả-và-đặc-tả-đầu-ra)
15. [Thiết kế thực nghiệm](#15-thiết-kế-thực-nghiệm)
16. [Phân tích lỗi và tình huống khó](#16-phân-tích-lỗi-và-tình-huống-khó)
17. [Phạm vi triển khai và tiêu chí hoàn thành](#17-phạm-vi-triển-khai-và-tiêu-chí-hoàn-thành)
18. [Cấu trúc mã nguồn, báo cáo và sản phẩm](#18-cấu-trúc-mã-nguồn-báo-cáo-và-sản-phẩm)
19. [Rủi ro và quyết định cần xác nhận](#19-rủi-ro-và-quyết-định-cần-xác-nhận)
20. [Tài liệu tham khảo](#20-tài-liệu-tham-khảo)

---

## 1. Căn cứ môn học và tiêu chí đánh giá

### 1.1. Cách sử dụng tài liệu

Đề cương CS221, bản cập nhật tháng 01/2023, xác định môn học tập trung vào các phương pháp và thuật toán NLP cơ bản, ứng dụng trên ngữ liệu, chọn đặc trưng và thuật toán, đánh giá hiệu quả và xây dựng chương trình Python [T01]. Slide giới thiệu môn học nêu rõ việc áp dụng lý thuyết, thử nghiệm và đánh giá, trình bày kết quả [T02]. Vì vậy, đồ án này nên là một nghiên cứu thực nghiệm có hệ thống, không phải chỉ là một ứng dụng gọi API kiểm duyệt văn bản.

Đã đối chiếu 17 tệp PDF được cung cấp (16 nội dung khác nhau; hai bản `14_phrase_structure_parsing` có cùng SHA-256). Một số slide Berkeley là PDF ảnh, được khảo sát qua trang render và các hình minh họa, không phải bản văn bản đầy đủ. Các tham chiếu trang trong tài liệu là số trang PDF tính từ 1. Tên và thứ tự chương trên LMS được dùng để tổ chức: Giới thiệu → Phân tích ý kiến → Ngữ nghĩa vector → Mô hình ngôn ngữ → Gán nhãn chuỗi → Phân tích cú pháp. Slide giới thiệu [T02, tr. 6] đánh số khác, bắt đầu từ phân tích cảm xúc và đặt mô hình ngôn ngữ trước ngữ nghĩa vector. Đây là khác biệt trình bày, không phải hai nội dung môn học khác nhau cần thực hiện riêng.

Quy ước:

- **Kiến thức môn học:** nội dung có căn cứ trong đề cương hoặc bài giảng, ghi [Txx].
- **Đề xuất áp dụng:** phương pháp chuyển kiến thức đó vào bài toán độc hại, chưa được giảng viên xác nhận là bắt buộc.
- **Mở rộng:** phương pháp ngoài trọng tâm đề cương hoặc cần thêm ngữ liệu, có thể làm nếu mang lại giá trị đo được.

### 1.2. Đối chiếu chuẩn đầu ra

| Chuẩn đầu ra [T01, tr. 3] | Minh chứng đề xuất trong đồ án |
|---|---|
| CLO1 — Đánh giá ưu, nhược điểm thuật toán ML áp dụng NLP | So sánh Bernoulli/Multinomial NB, Logistic Regression, FFNN; HMM/MEMM/CRF; phân tích lỗi, chi phí và giới hạn giả định. |
| CLO2 — Chọn đặc trưng và thuật toán phù hợp | Thực nghiệm count, binary, TF-IDF, character n-gram, embedding, POS và dependency features. |
| CLO3 — Đánh giá độ chính xác bài toán NLP | Confusion matrix, Precision/Recall/F1, đánh giá span, mức độ, perplexity và UAS/LAS nếu có parser gold. |
| CLO4 — Kỹ năng nghiên cứu | Câu hỏi nghiên cứu, đọc bài báo, tái lập baseline, phân tích ngữ liệu thủ công, diễn giải mẫu đúng/sai. |
| CLO5 — Cài đặt ứng dụng NLP bằng Python và thư viện | Pipeline Python; NLTK/Gensim/Scikit-learn tùy module; mô hình, script huấn luyện, kiểm thử và ứng dụng minh họa. |
| CLO6 — Nhận thức đúng đắn về môn học | Minh bạch nguồn dữ liệu và hạn chế, không quy kết người viết, không khẳng định kết quả chưa kiểm chứng. |

### 1.3. Khung điểm đồ án: tiêu chí thiết kế ưu tiên

Slide giới thiệu môn học [T02, tr. 16, 20–22] quy định đồ án cuối kỳ chiếm 50% điểm tổng kết; phần trình bày và cuốn báo cáo mỗi phần chiếm 50% điểm đồ án. Năm nhóm tiêu chí của khung điểm là:

| Tiêu chí trong slide | Điểm | Tài liệu/sản phẩm cần chuẩn bị |
|---|---:|---|
| Giới thiệu bài toán và thách thức | 2 | Định nghĩa độc hại, giới hạn đầu vào/đầu ra, các lỗi hệ thống hiện có, ví dụ đối chứng. |
| Trình bày ngữ liệu, phân tích thủ công | 2 | Phân tích 60–70 mẫu theo mức áp dụng của nhóm; bảng gán nhãn, hiện tượng ngôn ngữ, lý do, bất đồng và thống kê. |
| Phương pháp/mô hình kèm ví dụ từ ngữ liệu | 2 | Công thức, đặc trưng, mô hình, ví dụ tính toán/giải mã có thể tái lập trên mẫu dữ liệu thật. |
| Cài đặt thử nghiệm và đánh giá | 2 | Source code, dữ liệu, cấu hình, baseline, bảng kết quả trên tập test cố định. |
| Nhận xét, diễn giải một số mẫu đúng và sai | 2 | Error analysis, phân tích nguyên nhân, giới hạn và hướng cải thiện có bằng chứng. |

Source code và data phải khớp nội dung báo cáo, nếu thiếu hoặc không khớp có thể bị trừ điểm theo [T02, tr. 20]. Yêu cầu vượt baseline được slide nêu trực tiếp cho bài thực hành; với đồ án, việc so sánh baseline là phương pháp nghiên cứu đề xuất, không nên diễn giải thành một ngưỡng F1 bắt buộc khi chưa có quy định riêng.

**Kết luận:** Bám sát cả sáu chủ đề qua các thí nghiệm có mục đích. Đề cương không quy định một đồ án phải cài đặt mọi thuật toán đã học; không nên ép tất cả vào pipeline chính. Slide [T02, tr. 24–25] yêu cầu đề tài nằm trong các vấn đề đã học; những hướng khác cần thảo luận giảng viên. Nên trình bày đề tài là phân loại văn bản + gán nhãn chuỗi + khai thác ngữ nghĩa/cú pháp, với đánh giá mức độ và giải thích là phần nghiên cứu bổ sung.

### 1.4. Ma trận nội dung môn học → nhiệm vụ nghiên cứu

| Chủ đề (thứ tự LMS) | Nội dung bài giảng/đề cương | Vận dụng cụ thể | Bằng chứng |
|---|---|---|---|
| 1. Giới thiệu | NLU/NLG, cơ sở ngôn ngữ học, sự mơ hồ, ứng dụng [T02–T03] | Phân tích đặc trưng tiếng Việt, xác định bài toán, corpus, tiền xử lý và bất định | Corpus audit, taxonomy hiện tượng ngôn ngữ |
| 2. Phân tích ý kiến | Bayes, Bernoulli/Multinomial NB, LR, regularization, FFNN, CNN [T04–T06] | So sánh mô hình phân loại; sentiment là đầu ra bổ trợ | Confusion matrix, Macro-F1, ví dụ tính toán và giải thích hệ số |
| 3. Ngữ nghĩa vector | Term-document/context, cosine, TF-IDF, PMI/PPMI, SVD, embeddings, FastText, RNN/attention, BERT [T07–T08] | Biểu diễn văn bản, khám phá từ gần nghĩa, chống biến thể và từ ngoài từ vựng | Thực nghiệm giữ cố định classifier, OOV slice, nearest neighbors |
| 4. Mô hình ngôn ngữ | N-gram, Markov, MLE, smoothing, interpolation, perplexity; log-linear/FFNN LM, RNN LM [T09–T10] | Xếp hạng ứng viên chuẩn hóa theo ngữ cảnh | Perplexity, độ chính xác chuẩn hóa, downstream F1; RNN LM là đối chứng nâng cao |
| 5. Gán nhãn chuỗi | POS, NER, HMM, Viterbi, MEMM, label bias, CRF [T11–T12]; neural sequence labeling [T01] | Toxic spans bằng BIO; POS làm đặc trưng | HMM/CRF, MEMM nếu đủ điều kiện; token/span/char F1 |
| 6. Phân tích cú pháp | CFG/PCFG, CKY, transition-based parsing, graph-based, Chu–Liu–Edmonds [T13–T16] | Phân tích cụm từ, quan hệ công kích, phủ định, trích dẫn | Mini CKY, giải mã CLE, phân tích cây và ablation cú pháp |

## 2. Bài toán và phạm vi

### 2.1. Đặt vấn đề

Nội dung độc hại trong tiếng Việt có thể xuất hiện dưới dạng chửi tục, xúc phạm trực tiếp, hạ thấp, đe dọa, kích động thù ghét hoặc công kích gián tiếp. Bình luận mạng xã hội có nhiều biến thể ký tự, tiếng lóng, thiếu dấu, trộn ngôn ngữ, emoji và ngữ cảnh không đầy đủ. Hệ thống dựa vào từ khóa đơn thuần dễ bỏ sót biến thể hoặc đánh dấu nhầm lời phê bình, câu trích dẫn và câu phản đối hành vi xúc phạm.

Mục tiêu là đánh giá **nội dung của văn bản**, không đánh giá nhân cách, ý định thật sự hay độ nguy hiểm của người viết. Kết quả mang tính hỗ trợ kiểm duyệt, không thay thế quyết định của con người.

### 2.2. Các khái niệm không được đánh đồng

| Khái niệm | Định nghĩa vận hành |
|---|---|
| Sentiment | Sắc thái tích cực/trung tính/tiêu cực đối với đối tượng. |
| Toxicity | Dấu hiệu ngôn ngữ gây hại, công kích, xúc phạm hoặc đe dọa theo chính sách gán nhãn. |
| Offensive | Ngôn ngữ xúc phạm hoặc phản cảm theo tiêu chí bộ dữ liệu. |
| Hate speech | Phát ngôn thù ghét theo hướng dẫn của bộ dữ liệu; không mặc định mọi câu chửi là hate speech. |
| Severity | Mức độ nghiêm trọng của nội dung theo rubric riêng, khác nhãn loại. |
| Confidence | Mức độ tin cậy của dự đoán, cần được hiệu chỉnh/đánh giá, không phải severity. |
| Toxic span | Vị trí ký tự/từ được gán là bằng chứng độc hại. |
| Attribution | Đóng góp của đặc trưng vào dự đoán cụ thể của mô hình. |
| Context ambiguity | Không đủ thông tin để xác định cách sử dụng từ ngữ hay đối tượng. |

### 2.3. Đầu vào và đầu ra

- Đầu vào chính: một bình luận hoặc bài đăng ngắn bằng văn bản tiếng Việt (có thể chứa teencode, emoji, tiếng Anh xen kẽ); ngữ cảnh hội thoại là tùy chọn nâng cao.
- Đầu ra: nhãn CLEAN/OFFENSIVE/HATE tương thích ViHSD; xác suất từng nhãn nếu có hiệu chỉnh; mức độ 0–4 và điểm quy đổi 0–100; span trên văn bản gốc; giải thích có bằng chứng; cảnh báo thiếu ngữ cảnh khi cần.
- Đầu ra phụ trợ: sentiment, đối tượng bị công kích nếu xác định được, cờ phủ định/trích dẫn, bảng phân tích đặc trưng.
- Ngoài phạm vi: ảnh, âm thanh, video, phát hiện tin giả, đánh giá con người, kiểm duyệt tự động không có giám sát, thu thập mạng xã hội theo thời gian thực, truy tìm danh tính. Không giả định phát hiện được mọi tiếng lóng hoặc mỉa mai.

### 2.4. Các bài toán con

| Mã | Bài toán | Dạng học | Đơn vị dự đoán |
|---|---|---|---|
| P1 | Chuẩn hóa văn bản phi chuẩn | Rule-based / xếp hạng ứng viên | Token hoặc chuỗi ký tự |
| P2 | Phân loại độc hại | Supervised multiclass | Bình luận |
| P3 | Phân tích ý kiến bổ trợ | Supervised multiclass | Bình luận |
| P4 | Định vị đoạn độc hại | Supervised sequence labeling | Token → vị trí ký tự |
| P5 | Xác định dấu hiệu cú pháp/ngữ cảnh | Parsing + feature extraction | Quan hệ/cụm từ |
| P6 | Đánh giá mức độ | Ordinal classification / heuristic đối chứng | Bình luận |
| P7 | Giải thích | Feature attribution + evidence aggregation | Bình luận và span |
| P8 | Xử lý bất định | Calibration / selective prediction | Bình luận |

P2, P4, P6, P7 là trục sản phẩm. P1, P3, P5 và P8 hỗ trợ nghiên cứu. Không cần một mô hình đa nhiệm duy nhất; dữ liệu của từng bài toán có nhãn khác nhau.

### 2.5. Ví dụ đối chứng (do tài liệu tự xây dựng, không phải mẫu corpus)

| Văn bản | Nhãn dự kiến | Điều cần học |
|---|---|---|
| Sản phẩm này chất lượng rất tệ. | CLEAN | Tiêu cực không đồng nghĩa độc hại. |
| Bạn nói sai rồi, kiểm tra lại nhé. | CLEAN | Phản biện nội dung. |
| Mày đúng là đồ ngu. | OFFENSIVE | Công kích đối tượng trực tiếp. |
| Đừng gọi người khác là đồ ngu. | CLEAN trong cách đọc phản đối xúc phạm | Phạm vi ngăn cản; vẫn có thể chứa từ phản cảm. |
| Nó bảo tôi là "đồ ngu". | Phụ thuộc quy tắc trích dẫn | Phân biệt thuật lại và tán thành. |
| Bạn giỏi quá, làm gì cũng sai. | Có thể OFFENSIVE | Mỉa mai, hạ thấp; cần ngữ cảnh. |
| Mày đúng là đ.ồ n.g.u. | OFFENSIVE | Chuẩn hóa biến thể và offset. |
| Tao sẽ đánh mày. | Độc hại nghiêm trọng theo rubric; nhãn loại theo guideline | Đe dọa không tự động là HATE. |
| Chúng ta nên tôn trọng mọi người. | CLEAN | Không suy đoán độc hại từ chủ đề. |

Các nhãn trên minh họa thiết kế. Khi dùng ViHSD, phải giữ định nghĩa và nhãn gốc, không tự ý sửa nhãn để phù hợp ví dụ.

## 3. Câu hỏi nghiên cứu và đóng góp dự kiến

### 3.1. Câu hỏi chính

| RQ | Câu hỏi | Thực nghiệm/đầu ra |
|---|---|---|
| RQ1 | Các phương pháp phân loại theo bài giảng khác nhau thế nào khi nhận diện độc hại? | So sánh NB, LR, FFNN, mô hình nâng cao; Macro-F1 và phân tích lỗi. |
| RQ2 | Chuẩn hóa, đặc trưng ký tự và vector ngữ nghĩa có cải thiện nhận diện ngôn ngữ phi chuẩn và OOV không? | Ablation normalization/feature; bộ test biến thể/từ chưa gặp. |
| RQ3 | Gán nhãn chuỗi có xác định được bằng chứng độc hại chính xác không? | Dictionary vs HMM/MEMM/CRF; char-F1, span-F1. |
| RQ4 | Có thể đánh giá mức độ nghiêm trọng nhất quán với rubric con người không? | Annotation agreement; ordinal model/heuristic; MAE mức, QWK. |
| RQ5 | Kết hợp thông tin từ loại/cú pháp có giúp giảm đánh dấu nhầm phản biện, trích dẫn và phủ định không? | LR lexical vs LR lexical+syntax, hard subset FPR. |
| RQ6 | Giải thích có bằng chứng và nhất quán với dự đoán đến đâu? | Span overlap, human review, masking/feature contribution. |

RQ1–RQ4 và RQ6 là phần chính; RQ5 thực hiện dưới dạng thí nghiệm có phạm vi rõ, không đòi huấn luyện parser hoàn chỉnh ngay. Hướng mở rộng: sentiment auxiliary feature có giúp giảm false positives? Mô hình ngôn ngữ có cải thiện chuẩn hóa? Nếu mở rộng, chỉ đánh giá khi dữ liệu phù hợp.

### 3.2. Giả thuyết (chưa kiểm chứng)

- H1: LR với đặc trưng word+character n-gram vượt mô hình từ khóa trên Macro-F1, đặc biệt với văn bản biến thể.
- H2: FastText giảm tỷ lệ OOV so với Word2Vec; chưa chắc tăng F1 nếu biến thể có nghĩa khác hoặc embedding huấn luyện không phù hợp miền.
- H3: CRF khai thác đặc trưng và phụ thuộc nhãn tốt hơn HMM trên toxic spans; cần xác minh bằng test.
- H4: Đặc trưng cú pháp giúp phân biệt một số trường hợp cùng từ khóa nhưng khác chức năng giao tiếp; parser lỗi có thể làm giảm hiệu quả.
- H5: Điểm ordinal dựa trên rubric độc lập phù hợp với người gán nhãn hơn việc sử dụng xác suất nhãn độc hại làm điểm severity.

### 3.3. Đóng góp có thể đạt được

1. Benchmark tái lập nhiều phương pháp nền tảng trên tiếng Việt, có kiểm soát dữ liệu và đặc trưng.
2. Bộ phân tích thủ công các hiện tượng ngôn ngữ khó và tập thử thách tách biệt.
3. Rubric mức độ độc hại có hướng dẫn gán nhãn và đo đồng thuận; mô hình ordinal hoặc baseline quy tắc có kiểm chứng.
4. Kết hợp span gán nhãn, đóng góp đặc trưng, cú pháp và mức độ trong một kết quả có thể kiểm tra.

Đây là đóng góp dự kiến của đồ án học phần, không tuyên bố phương pháp mới ở cấp công bố khoa học khi chưa khảo sát đầy đủ công trình liên quan.

## 4. Ngữ liệu và quy trình gán nhãn

### 4.1. Bộ dữ liệu đề xuất (nguồn ngoài bài giảng, đã đối chiếu trang công bố)

| Nguồn | Thông tin và mục đích | Lưu ý |
|---|---|---|
| ViHSD [R01] | Khoảng 33.000 bình luận mạng xã hội, CLEAN/OFFENSIVE/HATE; dữ liệu phân loại chính | Xác minh phiên bản, ID nhãn, train/dev/test, giấy phép/hợp đồng sử dụng trước khi tải. |
| ViHOS [R02] | Khoảng 11.000 bình luận và 26.000 span gán nhãn; bài toán định vị độc hại | Dùng offset theo định dạng gốc; kiểm tra overlap với ViHSD và khác biệt guidelines. |
| ViCTSD [R03] | Bình luận mạng xã hội gán nhãn tính xây dựng và độc hại | Dùng đánh giá phân biệt góp ý và công kích; điều kiện truy cập có thể cần thỏa thuận. Không quy đổi TOXIC thành HATE mặc định. |
| ViLexNorm [R04] | 10.467 cặp văn bản gốc/chuẩn hóa | Tập huấn luyện/đánh giá chuẩn hóa độc lập; giấy phép CC BY-NC-SA 4.0 theo repo, mục đích nghiên cứu. |
| UIT-VSFC [R05] | Hơn 16.000 câu phản hồi sinh viên, nhãn sentiment | Phù hợp để thử phương pháp phân tích ý kiến, nhưng lệch miền mạng xã hội; nếu dùng, đánh giá thêm trên mẫu mạng xã hội có nhãn sentiment. |
| UD Vietnamese VTB [R06] | Treebank tiếng Việt có POS và quan hệ phụ thuộc; miền tin tức | Huấn luyện/đánh giá POS/parser; lệch miền bình luận; CC BY-SA 4.0. |
| Tập severity riêng | Mẫu có nhãn mức độ 0–4 theo rubric, span/target nếu cần | Chưa có; cần gán nhãn và đo đồng thuận. Không dùng nhãn ViHSD làm mức độ. |
| Challenge set riêng | Các cặp minimal pairs, biến thể, phủ định, OOV, trích dẫn, góp ý | Chỉ dùng làm test chẩn đoán; không điều chỉnh mô hình dựa trên test. |

Không gộp các nguồn thành một dataset nhiều nhãn khi chúng có định nghĩa khác nhau. Mỗi mô hình có `dataset_version`, `label_schema`, `split_version` riêng; khi tích hợp, thống nhất hợp đồng đầu ra, không bắt buộc tất cả corpus có chung nhãn. Nếu một bình luận xuất hiện trong nhiều nguồn, đặc biệt ViHSD/ViHOS/ViLexNorm, cần loại rò rỉ trước khi đánh giá hệ thống kết hợp. Các nguồn trên đã được xác minh về sự tồn tại, chưa tải xuống và chưa kiểm toán nội dung/giấy phép đầy đủ trong lần brainstorm này.

### 4.2. EDA — phân tích thống kê trước huấn luyện

- Số lượng mẫu từng split, phân bố nhãn và tỷ lệ mất cân bằng; không dựa vào tổng số công bố thay cho thống kê tệp thực tế.
- Độ dài theo ký tự, âm tiết, từ/subword; tỷ lệ rỗng, trùng, Unicode lỗi; ký hiệu và emoji.
- Tỷ lệ không dấu, biến thể, teencode, từ không có trong từ vựng train; độ phủ lexicon.
- Top unigram/bigram theo nhãn; PMI/PPMI theo ngữ cảnh, không suy luận quan hệ nhân quả.
- Với spans: số span mỗi bình luận, độ dài, tỷ lệ không có span, span không liên tục/biên không khớp token.
- Với severity: phân bố mức, chênh lệch giữa annotator, nhãn loại × mức độ.
- Phát hiện dữ liệu cá nhân, URL, tên tài khoản, trùng văn bản và near-duplicate; lưu log quyết định làm sạch.

### 4.3. Phân tích thủ công 60–70 mẫu — nội dung bắt buộc theo khung điểm

Đề xuất **65 mẫu** từ dữ liệu thực tế được phép dùng. Đây là con số cho phần phân tích ngữ liệu của đồ án, không phải số mẫu đủ để huấn luyện mô hình severity. Có thể chọn từ train/dev hoặc một tập audit riêng; tránh xem gold test trước khi đóng băng mô hình. Chọn phân tầng để nhìn được cả các trường hợp khó, ghi rõ không phải mẫu ngẫu nhiên đại diện cho tỷ lệ chung.

| Nhóm hiện tượng chính (mỗi mẫu chọn một nhóm chính, có thể thêm tag phụ) | Số mẫu đề xuất |
|---|---:|
| CLEAN thông thường, tích cực/trung tính | 8 |
| Phê bình hoặc phản biện tiêu cực nhưng CLEAN | 10 |
| OFFENSIVE trực tiếp / thô tục | 12 |
| HATE theo định nghĩa corpus | 8 |
| Viết sai, teencode, biến thể, không dấu | 10 |
| Phủ định, trích dẫn, phản đối xúc phạm | 7 |
| Mỉa mai, công kích ngầm, thiếu ngữ cảnh | 5 |
| Đe dọa/kích động hoặc mức độ cao | 5 |
| **Tổng** | **65** |

Nếu corpus không đủ một loại, ghi nhận thiếu và chọn nguồn được phép khác; không bịa dữ liệu hoặc sửa nhãn gốc. Mẫu synthetic chỉ nên tách riêng, không thay thế phần phân tích corpus thật nếu chưa được giảng viên đồng ý.

Mẫu bảng phân tích:

| id | source/split | văn bản ẩn danh | nhãn gốc | hiện tượng | sentiment (nếu gán) | span | target | severity | giải thích | bất đồng |
|---|---|---|---|---|---|---|---|---|---|---|
| DEMO-01 | synthetic | Sản phẩm này rất tệ. | — | Phê bình sản phẩm | NEG | [] | sản phẩm | 0 | Không có công kích cá nhân | — |
| DEMO-02 | synthetic | Mày là đồ ngu. | — | Xúc phạm trực tiếp | NEG | đồ ngu | cá nhân | 2 | Hạ thấp năng lực đối tượng | cần kiểm chứng |

Cần tổng hợp tần suất hiện tượng, mối liên hệ giữa nhãn, các ví dụ không thống nhất, khó khăn đặc trưng tiếng Việt và hệ quả đối với lựa chọn mô hình. Đưa ít nhất một ví dụ thật từ ngữ liệu vào mỗi phương pháp quan trọng trong báo cáo, đúng yêu cầu [T02, tr. 21].

### 4.4. Gán nhãn severity và dữ liệu bổ sung

- Xây dựng hướng dẫn gán nhãn: đơn vị bình luận, định nghĩa mức 0–4, các trường hợp giáp ranh, có/không ngữ cảnh, nhãn chưa thể quyết định.
- Pilot khoảng 100–150 mẫu có đánh giá độc lập chồng lấp; có thể dùng một phần tập audit nhưng giữ nguồn và mục đích riêng. Đo Krippendorff's alpha ordinal, báo phân bố bất đồng; chỉnh hướng dẫn trên pilot, không chỉnh rubric dựa vào test.
- Mở rộng dự kiến 600–1.500 mẫu nếu chọn học ordinal; đây là mục tiêu khảo sát, không đảm bảo đủ cho mô hình phức tạp. Nếu ít dữ liệu, dùng heuristic hoặc logistic ordinal đơn giản, nêu giới hạn và khoảng bất định.
- Gán mức độc lập với nhãn loại gốc; nếu có nhãn nhạy cảm, chỉ lưu thông tin văn bản thể hiện, không suy ra thuộc tính của người viết. Cho phép `ambiguous`/`insufficient_context` và phân xử bất đồng; giữ nhãn thô để phân tích.
- Dữ liệu dùng để chọn trọng số hoặc huấn luyện không được sử dụng làm test. Mẫu mức độ cao cần có độ phủ phù hợp nhưng không làm mất thông tin phân bố tự nhiên; báo phương pháp lấy mẫu.

### 4.5. Schema và quy tắc offset

```json
{
  "id": "DEMO-02",
  "source": "synthetic_example",
  "split": null,
  "original_text": "Mày là đồ ngu.",
  "normalized_text": "Mày là đồ ngu.",
  "toxicity_label": null,
  "severity_annotations": [2, 2, 3],
  "severity_consensus": 2,
  "toxic_spans": [{"start": 7, "end": 13, "text": "đồ ngu"}],
  "span_coordinate_system": "unicode_codepoint_half_open_original",
  "target": "cá nhân",
  "phenomena": ["direct_insult"],
  "context_available": false,
  "is_synthetic": true
}
```

Đây là minh họa schema, không phải dữ liệu đã được gán nhãn. `end` không bao gồm ký tự tại vị trí end; Python `text[start:end]` phải bằng `text` của span. Nếu corpus dùng danh sách vị trí ký tự, chuyển đổi bảo toàn biên và lưu dữ liệu gốc. Frontend JavaScript có thể đếm UTF-16 khác Python code point với emoji; quy định chuyển đổi hoặc gửi span đã trích cùng offset.

### 4.6. Split, rò rỉ và đạo đức

Giữ official split khi phù hợp; nếu tự chia, có thể dùng 80/10/10 hoặc 70/15/15 có phân tầng và nhóm duplicate/nguồn cùng câu. Tập train duy nhất dùng để fit từ vựng, IDF, embedding tự học, lexicon khai thác và mô hình; dev để chọn cấu hình, trọng số, threshold, calibration; test khóa đến đánh giá cuối. Với mô hình được huấn luyện trước, không thể đảm bảo dữ liệu chưa xuất hiện trong pretraining; khi báo OOV phải nêu rõ OOV so với train downstream, không tuyên bố chưa từng xuất hiện trong mọi dữ liệu tiền huấn luyện.

Ẩn danh dữ liệu cá nhân, tuân thủ điều khoản nguồn; không đăng lại nội dung độc hại hoặc corpus hạn chế quyền chia sẻ nếu chưa được phép. Hướng dẫn annotator có quyền bỏ qua nội dung gây khó chịu, không ép tiếp xúc; phân tích nội dung chứ không đánh giá tác giả.

## 5. Kiến trúc hệ thống

### 5.1. Luồng xử lý đề xuất

```mermaid
flowchart TD
    A[Văn bản gốc] --> B[Kiểm tra đầu vào và tiền xử lý có ánh xạ offset]
    B --> C[Chuẩn hóa ứng viên bằng luật và N-gram LM]
    B --> D[Đặc trưng gốc: ký tự, emoji, dấu câu]
    C --> E[Tách từ và biểu diễn vector]
    E --> F[Phân loại độc hại: NB / LR / FFNN / mô hình nâng cao]
    D --> F
    E --> G[POS và Dependency Parsing]
    G -. đặc trưng cú pháp .-> F
    E --> H[Toxic Span Tagger: HMM / CRF]
    G -. đặc trưng từ loại .-> H
    E --> I[Sentiment - mô hình bổ trợ]
    F --> J[Đánh giá mức độ - mô hình ordinal hoặc rubric]
    H --> J
    G --> J
    I -. kiểm chứng hữu ích .-> J
    F --> K[Attribution và độ tin cậy]
    H --> L[Giải thích có bằng chứng]
    G --> L
    J --> L
    K --> L
    L --> M[Kết quả nhãn, điểm, spans, giải thích, cảnh báo]
```

Các mũi tên thể hiện phương án thử nghiệm, không bắt buộc module mức độ dùng dự đoán của tất cả mô hình. Huấn luyện stacking (nếu dùng dự đoán upstream làm feature) phải sinh out-of-fold predictions trên train hoặc dùng tập train riêng; không dùng gold labels/span ở train rồi dự đoán ở test mà không đo chênh lệch oracle/inference. Có thể triển khai đơn giản hơn: các mô hình độc lập đọc cùng văn bản, hợp nhất đầu ra, chỉ dùng feature thực sự có sẵn khi inference.

### 5.2. Hợp đồng module

| Module | Input | Output | Tiêu chí kiểm chứng |
|---|---|---|---|
| Preprocessing | raw | raw, norm, tokens, offset map, feature flags | Không mất dấu hiệu quan trọng; round-trip span |
| Language model | ứng viên chuẩn hóa, ngữ cảnh | xếp hạng hoặc giữ nguyên | Perplexity/normalization accuracy, không tự đổi nghĩa |
| Vectorizer | raw/norm/tokens | sparse/dense features | Fit train; tỷ lệ OOV; phiên bản vocabulary |
| Classifier | features | nhãn, xác suất/scores | Macro-F1, per-class recall, calibration |
| Span tagger | tokens, POS tùy chọn | BIO, spans theo gốc | Character/token/span F1 |
| Syntax analyzer | tokens | POS, dependency tree, cues | UAS/LAS trên gold hoặc audit quan hệ |
| Severity assessor | text/features, cues | phân phối mức 0–4, score quy đổi | QWK, MAE, agreement, coverage |
| Explainer | outputs + model internals | evidence, attribution, template | Faithfulness, span agreement, review |
| Decision support | outputs | allow/review/uncertain theo policy | Coverage, false-positive/negative tradeoff |

Nếu POS/parser/span lỗi hoặc không có, trả `null` kèm trạng thái, không bịa bằng chứng. Không biến lỗi module thành nhãn CLEAN.

## 6. Tiền xử lý tiếng Việt

### 6.1. Hai luồng dữ liệu song song

- Luồng raw: giữ nguyên chuỗi gốc để giải thích, tính character n-gram, dấu câu/emoji/viết hoa và kiểm tra biến thể.
- Luồng normalized: Unicode NFC có ánh xạ về gốc, chuẩn hóa khoảng trắng, mask URL/mention có kiểm soát, xử lý lexical variants, tách từ theo công cụ phù hợp.
- Duy trì `raw_to_norm`/`norm_to_raw` dưới dạng đoạn ký tự; nếu ghép nhiều ký tự thành một, span trả về hợp của các đoạn gốc. Không đánh dấu nhầm phần ngoài span khi ánh xạ không liên tục; lưu cờ `approximate` nếu không thể khôi phục chính xác.

### 6.2. Các bước và thí nghiệm

| Bước | Ví dụ | Lưu ý |
|---|---|---|
| Unicode/whitespace | dấu Unicode tổ hợp → NFC | Không xóa dấu tiếng Việt; kiểm tra offset trước/sau. |
| URL/mention | @tên → USER | Giữ dấu hiệu nhắc đối tượng, không lưu định danh nếu không cần. |
| Case normalization | NGU → ngu ở luồng norm | Giữ tỷ lệ in hoa trong feature. |
| Lặp ký tự | nguuuu → ngu nếu là ứng viên hợp lệ | Không cắt mọi từ lặp; có thể là tên riêng hoặc sắc thái. |
| Viết biến thể | đ.ồ n.g.u. → đồ ngu | Luật giới hạn theo ứng viên/lexicon; không xóa mọi dấu chấm. |
| Teencode | ko → không | Một số từ đa nghĩa; dùng ngữ cảnh và giữ nguyên nếu không chắc. |
| Không dấu | khong → không (ứng viên) | Không phục hồi dấu hàng loạt nếu mơ hồ. |
| Emoji/dấu câu | 😡, !!! | Giữ hoặc map sang đặc trưng, không mặc định độc hại. |
| Tách từ | xúc phạm → xúc_phạm | Tách từ là bài toán khác với subword tokenization; align khi chuyển đổi. |

Không xóa stopwords mặc định: đại từ, từ phủ định, từ chỉ mức độ là tín hiệu quan trọng. Tách từ tiếng Việt có thể dùng VnCoreNLP/underthesea; với PhoBERT thực hiện segmentation đúng hướng dẫn của phiên bản mô hình. Không dịch tiếng Anh sang tiếng Việt tự động nếu làm thay đổi ý nghĩa.

### 6.3. Đánh giá normalization

So sánh leave-as-is, normalization rule, rule+LM trên tập ViLexNorm. Dùng token-level normalization accuracy và Error Reduction Rate (ERR) theo quy ước của bài báo [R04]. Nếu dùng edit distance, định nghĩa WER với cùng tokenization; không tự nhận WER là chỉ số chính thức của ViLexNorm. Thử thêm cùng classifier và cùng split trên raw/norm/raw+norm; báo lỗi thay đổi nghĩa và ảnh hưởng xuống toxic span.

## 7. Biểu diễn ngữ nghĩa vector

**Căn cứ:** [T07] tr. 6–18 (distributional semantics, term-document, cosine, TF-IDF, PMI), tr. 30–39 (sparse/dense, SVD/LSA, embedding); [T08] tr. 6–12 (OOV/FastText), tr. 46 trở đi (contextual embeddings, BERT).

### 7.1. Các mức biểu diễn

| Phương pháp | Cơ chế và cách sử dụng | Vai trò |
|---|---|---|
| Binary BoW | Có/không có token | Bernoulli NB baseline |
| Count BoW | Số lần token xuất hiện | Multinomial NB baseline |
| Word TF-IDF (1–2 gram) | Tần suất có trọng số IDF | LR, FFNN hoặc NB với feature không âm |
| Character TF-IDF (3–5 gram, thử nghiệm) | Đặc trưng chuỗi ký tự | Biến thể, không dấu, OOV |
| Term-context + PPMI | Đồng xuất hiện trong cửa sổ từ | Học ngữ nghĩa theo giả thuyết phân bố |
| SVD / LSA | Giảm chiều ma trận sparse | So sánh biểu diễn dày và thưa |
| Word2Vec | Skip-gram/CBOW học từ-ngữ cảnh | Vector từ tĩnh; OOV cần fallback |
| FastText | Biểu diễn từ bằng subword ký tự | Thử cải thiện từ chưa có trong từ vựng |
| PhoBERT | Biểu diễn theo ngữ cảnh | Đối chứng nâng cao, không thay thế mô hình nền tảng |

### 7.2. Công thức cốt lõi

Với từ t, tài liệu d, số tài liệu N và document frequency df(t), minh họa TF-IDF:

`tfidf(t,d) = tf(t,d) × log(N / df(t))`.

Scikit-learn có biến thể smoothing và chuẩn hóa khác; báo chính xác công thức thực tế sử dụng. Cosine similarity: `cos(u,v) = (u·v)/(||u|| ||v||)` nếu hai vector có norm khác 0. PMI: `log(P(w,c)/(P(w)P(c)))`; PPMI lấy max(0, PMI). Chỉ tính các xác suất hợp lệ, giới hạn từ hiếm để tránh PMI bị thổi phồng. SVD truncated: `M ≈ U_k Σ_k V_k^T`.

Ví dụ minh họa (vector giả định): u=(2,1,0), v=(1,2,0), w=(0,0,1). Cosine(u,v)=4/5=0,8; cosine(u,w)=0. Hai từ thường xuất hiện trong ngữ cảnh tương tự có thể gần nhau, nhưng từ trái nghĩa cũng có thể đồng ngữ cảnh. Không coi cosine cao với từ xúc phạm là kết luận độc hại.

### 7.3. Cách xây dựng thí nghiệm

- Xây term-document/term-context trên train; trình bày một ma trận nhỏ từ corpus thật, tính TF-IDF, cosine và các từ gần nhau.
- Gensim Word2Vec/FastText: giữ cùng dữ liệu train, dimension, cửa sổ, min_count và random seed; thử 100/200 chiều trên dev. Có thể dùng embedding tiền huấn luyện nếu có nguồn/giấy phép, báo khác biệt dữ liệu huấn luyện.
- Vector bình luận = mean embedding hoặc TF-IDF weighted mean; OOV Word2Vec bỏ qua/UNK, nếu không còn token thì xử lý fallback rõ. Cố định LR hoặc FFNN để tách ảnh hưởng representation khỏi architecture.
- So sánh count, TF-IDF, word+char, mean Word2Vec, mean FastText, optional PPMI-SVD; báo Macro-F1, độ phủ OOV, thời gian và lỗi.
- OOV challenge: (i) biến thể chính tả của từ đã gặp, (ii) từ/cụm xúc phạm khác chưa xuất hiện trong train, (iii) cùng từ nhưng ngữ cảnh không độc hại. Tách kết quả theo nhóm; không tuyên bố phát hiện mọi từ mới.

Có thể dùng cosine truy xuất ứng viên lexicon (chỉ từ train) và yêu cầu kiểm tra thủ công. Không tự động thêm từ gần nghĩa vào danh sách cấm. PCA/t-SNE chỉ để minh họa; không dùng hình cụm vector làm bằng chứng hiệu quả phân loại.

## 8. Mô hình ngôn ngữ

**Căn cứ:** [T09] tr. 12–19 (chain rule, Markov, MLE), tr. 32–47 (perplexity, smoothing, interpolation), tr. 48–58 (Kneser–Ney và backoff); [T10] tr. 14–21 (log-linear LM), tr. 29–43 (neural LM và RNN), tr. 49–53 (character LM và hạn chế).

### 8.1. Mục tiêu ứng dụng: chọn ứng viên chuẩn hóa, không chấm điểm độc hại bằng perplexity

N-gram feature trong classifier khác N-gram language model: mô hình ngôn ngữ ước lượng xác suất chuỗi từ. Hướng nghiên cứu chính là dùng xác suất ngữ cảnh để xếp hạng nhiều ứng viên chuẩn hóa, kết hợp dữ liệu lexical normalization.

`P(w1,...,wn,STOP) ≈ ∏ P(w_i | w_{i-n+1},...,w_{i-1})`, với ký hiệu START/STOP và chỉ số phù hợp bậc n-gram. Bigram MLE: `P(w|h)=C(h,w)/C(h)`. Add-k smoothing: `(C(h,w)+k)/(C(h)+k|V|)`. Với interpolation: `λ1 P_uni + λ2 P_bi + λ3 P_tri`, λ không âm, tổng bằng 1. Chọn k và λ bằng dev; ánh xạ từ hiếm thành UNK trên train.

Ví dụ giả định: trong ngữ cảnh "tôi ... đồng ý", ứng viên "không" và "khung" được tạo từ bộ luật/lexicon. LM so sánh log xác suất chuỗi trong ngữ cảnh, không tự suy ra từ độc hại. Hàm xếp hạng: `score(c)=log P_LM(sentence_c) − λ·edit_cost(original,c) + μ·log P_lex(c|original)` (số ứng viên nhỏ, λ/μ chọn dev; nếu khác số token, dùng log xác suất chuẩn hóa độ dài). Có thể giữ nguyên nếu chênh lệch nhỏ hoặc không có ứng viên đáng tin cậy.

### 8.2. Thiết kế thực nghiệm

1. NLTK hoặc code Python đếm N-gram; huấn luyện unigram, bigram, trigram trên corpus train phù hợp (văn bản chuẩn hóa).
2. So sánh MLE (báo trường hợp xác suất 0), add-k và interpolation; Kneser–Ney là đối chứng nâng cao nếu triển khai đúng xác suất.
3. Perplexity `exp(−1/N ∑ log P(w_i|context_i))`; so sánh cùng vocabulary, test, tokenizer và cách đếm STOP; không so trực tiếp PP word-level với char-level.
4. Đánh giá normalization: leave-as-is, dictionary-only, dictionary+LM. Đo độ chính xác/ERR, lỗi đổi nghĩa, downstream toxicity F1 trên cùng tập.
5. Nếu đủ nguồn lực, RNN LM dự đoán token tiếp theo với `h_t=tanh(W_x x_t + W_h h_{t−1}+b)` và softmax, tối ưu cross-entropy; so perplexity và chất lượng xếp hạng với N-gram. Một BiLSTM classifier không tự động được tính là thực nghiệm RNN language model.

Mô hình ngôn ngữ có thể ưa câu phổ biến hơn câu đúng ý người viết. Không thay thế từ chỉ vì câu mới có xác suất cao hơn; không dùng PP cao làm tín hiệu quyết định độc hại. Không cần sinh văn bản độc hại để minh họa LM.

## 9. Phân loại và phân tích ý kiến

**Căn cứ:** [T04] mục 1.1–2.5 (SA, NB, đánh giá); [T05] tr. 2–14 và 21–51 (Bayes, feature, generative/discriminative, LR, regularization); [T06] tr. 19–41 (FFNN, activation, regularization), tr. 43–57 (CNN và pooling). Đề cương [T01] ghi NB, LR và FFNN là nội dung chính. Không lấy SVM làm thuật toán duy nhất thay cho LR.

### 9.1. Bộ mô hình chính

| ID | Mô hình | Đặc trưng | Mục đích |
|---|---|---|---|
| C0 | Majority / keyword rule | Nhãn đa số hoặc từ điển train | Sanity check, baseline đơn giản |
| C1 | Bernoulli Naive Bayes | Binary BoW | Kiểm tra tín hiệu xuất hiện từ |
| C2 | Multinomial Naive Bayes | Count BoW, thử TF-IDF không âm | Đối chiếu tần suất từ |
| C3 | Multinomial Logistic Regression | Word TF-IDF | Baseline discriminative mạnh và dễ giải thích |
| C4 | Logistic Regression | Word + character TF-IDF + feature phi chuẩn | Đề xuất cải thiện C3; ablation từng nhóm |
| C5 | FFNN/MLP | Dense embedding hoặc sparse feature phù hợp | Nội dung mạng nơ-ron truyền thẳng |
| C6 | CNN hoặc BiLSTM | Word2Vec/FastText + sequence | Mở rộng từ slide, so hiệu quả ngữ cảnh |
| C7 | Fine-tuning PhoBERT-base [R07] | Word segmentation + subword | Đối chứng pretrained Transformer, tùy tài nguyên |

C1–C5 nên có kết quả cài đặt được tái lập. C6/C7 là nâng cao, chọn một hoặc cả hai nếu có giá trị rõ. SVM có thể bổ sung nếu muốn, nhưng không thay thế nhóm thuật toán đề cương. Không bắt buộc dự đoán C7 tốt nhất.

### 9.2. Naive Bayes

Với Multinomial NB, `log score(c|x)=log P(c)+∑_j count_j(x) log P(w_j|c)`. Ước lượng `P(w_j|c)=(count(w_j,c)+α)/(∑_k count(w_k,c)+α|V|)` với α>0. Bernoulli NB sử dụng hiện diện/không hiện diện: `log P(c)+∑_j[b_j log p_jc+(1−b_j)log(1−p_jc)]`. Cả hai dựa vào giả định độc lập có điều kiện theo lớp; từ/cụm tương quan có thể làm mô hình quá tự tin.

Ví dụ số giả định với vocabulary {đồ, ngu, tốt}: CLEAN counts=(1,0,5), OFFENSIVE=(4,3,0), prior bằng nhau, Laplace α=1. Câu "đồ ngu": CLEAN score=0,5×2/9×1/9=0,01235; OFFENSIVE score=0,5×5/10×4/10=0,1. Chuẩn hóa hai score trong ví dụ nhị phân cho posterior OFFENSIVE khoảng 0,89. Đây là minh họa công thức, không phải dữ liệu hay hiệu quả thực tế; triển khai 3 lớp theo ViHSD. Báo cáo cuối phải lặp lại bằng count thu từ corpus train thật.

### 9.3. Logistic Regression và FFNN

Multiclass LR: `z_c=b_c+w_c·x`, `p(c|x)=exp(z_c)/∑_k exp(z_k)`. Tối ưu negative log-likelihood với L2 hoặc L1 phù hợp solver; thử C (nghịch đảo cường độ regularization) trên dev. Trích `w_cj x_j` để giải thích logit theo feature; nếu so c với CLEAN, dùng `(w_c−w_CLEAN)·x + (b_c−b_CLEAN)`. Không coi hệ số toàn cục là mức độ độc hại của từ ở mọi câu.

FFNN: `h=ReLU(W_1 x+b_1)`, `p=softmax(W_2 h+b_2)`, cross-entropy, dropout/weight decay và early stopping. Có thể dùng mean embedding 100/200 chiều, hidden 64/128, lựa chọn dev; thông số chỉ là khởi điểm. So sánh LR và FFNN trên cùng representation để tách hiệu ứng phi tuyến. CNN 1D + global max pooling hoặc BiLSTM là nhánh nâng cao; BERT không bắt buộc bởi CLO.

### 9.4. Đặc trưng phân loại mở rộng

- Word/char n-gram; số từ/cụm lexicon (từ train hoặc nguồn hợp pháp, phiên bản hóa).
- Tỷ lệ viết hoa, lặp ký tự, số dấu câu, emoji; độ dài và OOV.
- POS n-gram, cờ đại từ, phủ định/trích dẫn, khoảng cách/quan hệ dependency từ độc hại tới đối tượng (mục 11).
- Word2Vec/FastText; sentiment score như feature tùy chọn (phải dự đoán OOF ở train nếu huấn luyện từ cùng dữ liệu; không dùng gold sentiment khi inference không có).

Không dùng tên nhóm người, địa danh, phương ngữ hoặc đại từ riêng lẻ làm điều kiện kết luận độc hại; chúng có thể xuất hiện hợp pháp. Phân tích thiên lệch với cặp câu chỉ thay đổi danh xưng mà giữ nguyên hành vi.

### 9.5. Phân tích ý kiến bổ trợ

Triển khai sentiment classifier POS/NEU/NEG bằng NB/LR nếu có corpus phù hợp, báo kết quả riêng. Nếu dùng UIT-VSFC [R05], báo lệch miền và kiểm chứng trên subset bình luận được gán sentiment độc lập. Không suy ra sentiment từ nhãn ViHSD. Mục đích là phân biệt tiêu cực về sản phẩm/hành vi với công kích người, không dùng sentiment để loại bỏ độc hại: câu hả hê/mỉa mai có thể độc hại dù biểu hiện vui vẻ.

### 9.6. Mất cân bằng và độ tin cậy

Báo support theo lớp. Thử class_weight (LR/FFNN thích hợp), oversampling chỉ trong train nếu cần; giữ dev/test nguyên phân bố. Ưu tiên Macro-F1, F1/Recall của OFFENSIVE và HATE, confusion matrix; không chọn chỉ theo accuracy. Ví dụ 80% CLEAN thì mô hình luôn CLEAN có accuracy 80% nhưng recall độc hại bằng 0. Nếu sử dụng xác suất để hiển thị confidence hoặc chuyển review, đánh giá Brier/ECE và calibrate trên dev; NB thường quá tự tin. Không dùng max probability để biểu diễn severity.

## 10. Gán nhãn chuỗi và xác định đoạn độc hại

**Căn cứ:** [T11] tr. 25–49 (sequence labeling, NER, HMM, estimation), tr. 50–75 (Viterbi); [T12] tr. 5–38 (HMM/Viterbi), tr. 40–57 (MEMM, greedy/Viterbi, label bias), tr. 58–74 (CRF, forward, Viterbi). Bài giảng dùng POS/NER; chuyển nhãn sang toxic spans là đề xuất ứng dụng cùng cấu trúc toán học.

### 10.1. BIO và dữ liệu

Với token `Mày | là | đồ | ngu | .`, nhãn `O | O | B-TOX | I-TOX | O`. B bắt đầu span, I tiếp tục span, O ngoài span. Nếu tokenizer coi `đồ_ngu` là một từ thì chỉ một nhãn B-TOX; vẫn phải khôi phục offset gốc. ViHOS [R02] cung cấp span người gán; cần kiểm tra format, span chồng lấp, span không liên tục, chính sách chuyển đổi. Giữ danh sách các đoạn ký tự thực tế làm gold chính khi đánh giá character-F1; nếu BIO không thể biểu diễn chồng lấp hoặc biên giữa token, báo mất mát và cân nhắc tokenizer cấp ký tự/âm tiết. Không dựa vào span của câu đã chuẩn hóa để thay đổi gold gốc.

### 10.2. HMM — mô hình sinh và Viterbi

`P(x,y)=P(y_1|START)∏_{t=2}^T P(y_t|y_{t−1}) × ∏_{t=1}^T P(x_t|y_t) × P(STOP|y_T)`.

Ước lượng transition/emission bằng count và smoothing từ BIO train; từ hiếm chuyển UNK hoặc nhóm ký tự. Viterbi log-space: `δ_t(j)=log P(x_t|j)+max_i[δ_{t−1}(i)+log P(j|i)]`; lưu backpointer rồi truy vết chuỗi tối ưu. Cấm transition START→I và O→I đối với BIO đơn giản; nếu sửa chuỗi sau giải mã, ghi rõ.

Ví dụ giả định một bước: δ trước ở B=log 0,12, O=log 0,3; transition B→I=0,7, O→I không hợp lệ; emission P(ngu|I)=0,4. Điểm đường tới I là log(0,12×0,7×0,4)=log 0,0336. Không chọn riêng nhãn mỗi token vì chuỗi tối ưu phụ thuộc transition. Báo cáo cần có bảng trellis nhỏ với các xác suất học từ dữ liệu thật.

### 10.3. MEMM và CRF

- MEMM: `P(y|x)=∏ P(y_t|y_{t−1},x,t)`, chuẩn hóa cục bộ theo nhãn trước; dùng logistic regression trên features token, cửa sổ ngữ cảnh, POS, ký tự, lexicon và nhãn trước; train với nhãn trước gold, decode bằng Viterbi hoặc greedy đối chứng. Local normalization có thể gây label bias như [T12, tr. 51–57]; Viterbi không tự loại bỏ label bias.
- Linear-chain CRF: `P(y|x)=exp(∑_t w·f(y_{t−1},y_t,x,t))/Z(x)`, `Z` tổng score mũ trên các chuỗi hợp lệ. Chuẩn hóa toàn cục; forward algorithm tính partition, Viterbi tìm chuỗi có score cao nhất. Có thể dùng sklearn-crfsuite, giải thích L1/L2, feature weights và transition weights.
- Neural token classifier (PhoBERT/XLM-R hoặc BiLSTM-CRF) là nâng cao. Cần alignment subword–token–raw; không gán trùng loss nếu chỉ học first subword, báo quy tắc. BERT attention không mặc định là giải thích nhân quả.

### 10.4. Feature engineering cho sequence labeling

| Nhóm | Ví dụ |
|---|---|
| Token | lower, raw, word shape, prefix/suffix, độ dài |
| Cửa sổ | token trước/sau, bigram, vị trí đầu/cuối |
| Phi chuẩn | lặp ký tự, ký hiệu chèn, không dấu, emoji |
| Lexicon | membership từ điển train, không quyết định nhãn đơn lẻ |
| POS/cú pháp | POS token/lân cận, dependency relation nếu có |
| Ngữ nghĩa | bucket similarity hoặc cluster embedding học từ train |

Baseline so sánh dictionary span, HMM, CRF; thêm MEMM làm thí nghiệm về chuẩn hóa cục bộ/toàn cục nếu đủ thời gian. Nếu triển khai POS HMM trên UD VTB độc lập, báo POS accuracy, OOV accuracy; nó không thay thế đánh giá toxic spans.

### 10.5. Đánh giá

- Token-F1 cho nhãn toxic (không để O chi phối); exact span F1 theo biên; character-F1 theo giao tập vị trí. Ví dụ gold={7,8,9,10,11,12}, pred={8,9,10,11,12}: P=1, R=5/6, F1=10/11≈0,909. Quy định trường hợp cả hai rỗng theo scorer gốc, báo riêng tập có/không span và dùng official evaluation nếu có.
- Báo false positive span trong trích dẫn/phủ định, missed spans, sai biên, nhiều span; hiển thị vị trí đúng trên văn bản gốc.
- Span là bằng chứng do mô hình tagger đề xuất; không đồng nghĩa classifier dự đoán dựa đúng vào span đó. Nếu classifier CLEAN nhưng tagger có span, ghi bất đồng để review, không tự ép nhãn.

## 11. Phân tích cú pháp

**Căn cứ:** [T13] tr. 11–30 (constituency, CFG, biểu diễn cây), tr. 44–49 (đánh giá constituents), tr. 53–77 (treebank, PCFG); [T14] tr. 4–5, 20–23, 54–65 (PCFG, CNF, CKY và tối ưu); [T15] tr. 2–8, 24–32, 48–60 (dependency, transition-based, graph-based, structured learning); [T16] tr. 25–29, 40–50, 51–54 (CLE, co/mở chu trình, arc scoring/learning).

### 11.1. Mục tiêu: từ token đơn lẻ đến quan hệ cấu trúc

Xác định ai/cái gì được nhắc đến, cụm nào đang được bổ nghĩa, từ phủ định chi phối hành vi nào, dấu hiệu câu tường thuật/trích dẫn. Phân biệt hai cách dùng cùng từ phản cảm:

- "Bạn là đồ ngu." — cấu trúc hướng trực tiếp tới người đối diện.
- "Đừng gọi bạn là đồ ngu." — có động từ gọi và dấu hiệu ngăn cản.

Cú pháp hỗ trợ nhận diện ngữ cảnh nhưng không đủ suy ra mỉa mai, ý định hoặc đối tượng ngầm. Không tự động xóa toxicity khi có "không" hoặc dấu ngoặc kép: "Tôi không nói đùa, mày rất ngu" vẫn có công kích.

### 11.2. Constituency parsing — CFG, PCFG, CKY

CFG gồm non-terminals, terminals, production rules, start symbol. PCFG gán xác suất mỗi quy tắc, tổng xác suất các quy tắc cùng vế trái bằng 1; xác suất một cây là tích các xác suất quy tắc được dùng. CKY chart parsing sử dụng CNF (quy tắc nhị phân và terminal, xử lý unary phù hợp) và dynamic programming.

Minh họa văn phạm nhỏ, không phải văn phạm đầy đủ tiếng Việt:

```text
S  -> NP VP
NP -> 'bạn' | 'tôi'
VP -> V ADJP
V  -> 'là'
ADJP -> 'ngu'
```

Cây minh họa: `(S (NP bạn) (VP (V là) (ADJP ngu)))`. Với grammar có nhiều phân tích, CKY xác suất chọn cây tối ưu: `chart[i,j,A]=max_{k,A→BC} P(BC|A) × chart[i,k,B] × chart[k,j,C]`. Lưu backpointer, dùng log-space để tránh underflow. Độ phức tạp điển hình O(n³) với grammar cố định.

Đề xuất một notebook mini: xây grammar cho một số mẫu công kích/phản đối, chuyển CNF, tính bảng CKY, hiển thị cây, các câu không parse được. Dùng grammar toy để minh họa kiến thức, không gọi là parser sản xuất. Nếu có constituency treebank được phép, có thể ước lượng PCFG và constituent labeled precision/recall/F1; không lấy accuracy độc hại làm độ chính xác parser. Không buộc tích hợp CFG parser vào pipeline nếu dependency phù hợp hơn.

### 11.3. Dependency parsing — phương án ứng dụng chính

Dependency tree là đồ thị có hướng từ head tới dependent, có root, không chu trình và mỗi nút không-root có đúng một head. Universal Dependencies cung cấp bộ quan hệ như `nsubj`, `obj`, `amod`, `advmod`, `cop`, `root`; sử dụng tagset thực tế của parser (VnCoreNLP và UD có thể khác nhau). Hai hướng trong slide:

- Transition-based: stack, buffer, arcs; classifier chọn hành động SHIFT/LEFT-ARC/RIGHT-ARC theo hệ transition. Học từ oracle/treebank. Nhanh, có hạn chế cấu trúc projective tùy biến thể.
- Graph-based: học score cho các cung ứng viên `s(h,d)`, score cây là tổng score cung; tìm cây có tổng score lớn nhất, cho phép cấu trúc non-projective với decoder phù hợp.

Trích feature: POS của head/dependent, hướng/khoảng cách, quan hệ subject/object, đường dependency từ span đến đối tượng, khoảng cách đến phủ định/trích dẫn, mẫu copula/động từ xúc phạm. Có thể dùng parser pretrained tiếng Việt cho feature; báo loại mô hình, phiên bản và tagset; không tuyên bố parser sử dụng CLE nếu chưa kiểm tra.

### 11.4. Chu–Liu–Edmonds (CLE) — thí nghiệm thuật toán riêng

Mục đích: giải mã cây phụ thuộc có tổng trọng số lớn nhất trên directed graph (arborescence). CLE không tự tạo score từ từ ngữ, không tự phân loại độc hại và không phải bộ xác định đối tượng công kích. Cần bộ chấm cung hoặc ma trận score giả định để minh họa. Tài liệu [T16, tr. 25] nêu chọn cung vào tốt nhất từng nút, phát hiện cycle rồi thay một cung để chu trình có lối vào; tr. 27–28 nêu contracting/expanding và bỏ cung vào ROOT.

Quy trình:

1. Tạo node ROOT và token; loại self-loop và cung vào ROOT, xử lý cung song song bằng score lớn nhất nếu dùng arc-factored không nhãn.
2. Với mỗi nút không-root, chọn cung vào có trọng số lớn nhất. Nếu không có cycle và tất cả nút reachable từ ROOT, đây là nghiệm tối ưu.
3. Nếu có cycle C, co C thành một supernode. Khi xét cung u→v đi vào C, hiệu chỉnh `w'(u→C)=w(u→v)−w(best_in(v))` (có thể cộng tổng trọng số C làm hằng số chung nếu theo biến thể tài liệu). Lưu cạnh gốc tương ứng, xử lý cung đi ra và song song.
4. Giải bài toán trên graph đã co, rồi mở chu trình; giữ các cung nội bộ đã chọn trừ cung vào nút v được thay bởi cung từ ngoài.
5. Kiểm tra connectivity, acyclic, one incoming edge mỗi node. Nếu yêu cầu đúng một token có head=ROOT, cần ràng buộc riêng (ví dụ thử từng root token, cấm các ROOT arc còn lại, chọn nghiệm hợp lệ tốt nhất). Root duy nhất của graph không tự bảo đảm đúng một ROOT-child.

Ví dụ số tự tạo, minh họa thuật toán không phải score học từ parser:

| Cung | Trọng số |
|---|---:|
| ROOT→A | 3 |
| ROOT→B | 2 |
| A→B | 5 |
| B→A | 4 |
| A→C | 2 |
| B→C | 3 |
| ROOT→C | 0 |

Chọn cung vào tốt nhất: B→A(4), A→B(5), B→C(3). A/B tạo chu trình; không thể chọn đồng thời. Cung ROOT→A sau hiệu chỉnh = 3−4=−1; ROOT→B = 2−5=−3. Cây tốt nhất giữ ROOT→A(3), A→B(5), B→C(3), tổng 11. Phương án ROOT→B(2), B→A(4), B→C(3), tổng 9. Đây là minh họa contraction/expansion; code phải xử lý cả nhiều chu trình/lồng nhau.

Mức triển khai đề xuất:

- Cốt lõi học thuật: notebook Python CLE giải mã ma trận nhỏ, hiển thị bước co/mở cycle, test so với brute force cho n nhỏ, kiểm tra invariant. Có thể đối chiếu thư viện graph như NetworkX; không chỉ gọi hàm rồi tuyên bố tự cài thuật toán.
- Thực nghiệm nâng cao: trên UD Vietnamese VTB [R06], train một arc scorer tuyến tính bằng đặc trưng POS/khoảng cách/hướng, dùng gold head trên train; có thể dùng structured perceptron theo [T15, tr. 56–60], [T16, tr. 51–54]. Decode với CLE; nếu chỉ dự đoán head không nhãn, báo UAS, không báo LAS. So với simple local-head baseline (kiểm tra cycle) và parser pretrained nếu cùng test/tokenization. Tách test treebank khỏi test toxicity.
- Ứng dụng: dùng cây thực do parser tiếng Việt tạo để trích features cho LR và CRF. Chỉ đưa cây do CLE tạo vào hệ thống nếu arc scorer đã được huấn luyện/kiểm chứng phù hợp; không dùng điểm giả định trong inference.

### 11.5. Thí nghiệm downstream và kiểm soát lỗi parser

C3/C4 lexical baseline vs cùng LR + POS vs + dependency features. Đo Macro-F1 tổng, false-positive rate trên CLEAN phản biện/trích dẫn/phủ định, recall trên OFFENSIVE/HATE, thay đổi khi parse thất bại. Nếu có annotated treebank gold thì đo UAS = tỷ lệ head đúng, LAS = tỷ lệ head+relation đúng (quy định punctuation); nếu không có gold miền mạng xã hội, audit thủ công một subset về độ đúng quan hệ/target, không báo UAS/LAS giả. Với câu thiếu chủ ngữ, chủ thể ngầm hoặc parser thiếu tin cậy, trả `target=unknown`; không suy ra danh tính thật.

## 12. Đánh giá mức độ độc hại

Đây là nội dung mở rộng nghiên cứu, không có thang severity 0–100 được quy định trong các bài giảng CS221 đã gửi. Cần định nghĩa, dữ liệu và thí nghiệm độc lập. Xác suất classifier là độ tin cậy nhãn; `P(OFFENSIVE)=0,95` không có nghĩa nghiêm trọng 95/100. HATE không mặc định luôn nghiêm trọng hơn OFFENSIVE; một đe dọa nghiêm trọng có thể không thuộc HATE theo guideline.

### 12.1. Rubric ordinal đề xuất

| Level | Điểm neo | Định nghĩa vận hành | Ví dụ minh họa |
|---:|---:|---|---|
| 0 | 0 | Không có nội dung độc hại theo rubric; phản biện hợp pháp | Sản phẩm này rất tệ. |
| 1 | 25 | Thô lỗ/ngôn ngữ thiếu văn minh, gây hại hạn chế | Cách nói cộc cằn hoặc chửi thề không nhắm người, tùy ngữ cảnh. |
| 2 | 50 | Xúc phạm, hạ thấp trực tiếp/gián tiếp | Mày là đồ ngu. |
| 3 | 75 | Công kích nghiêm trọng, làm nhục rõ hoặc kích động thù ghét đáng kể | Hạ thấp nghiêm trọng một đối tượng/nhóm theo rubric. |
| 4 | 100 | Đe dọa bạo lực trực tiếp hoặc kích động gây hại nghiêm trọng, dấu hiệu rõ | Tao sẽ đánh mày (đánh giá theo ngữ cảnh và tính rõ ràng). |

Cần thống nhất các ví dụ giáp ranh level 1/2, 2/3 và 3/4. Thang đo không đo tác hại thực tế, mức độ nguy hiểm của tác giả hoặc xác suất xảy ra bạo lực. Khi thiếu ngữ cảnh, annotator có thể chọn `uncertain`; không ép tất cả trường hợp vào mức cao. Từ tục xuất hiện trong câu phản đối không tự động là độc hại; tác động của lặp từ và dấu câu phải có ngữ cảnh.

### 12.2. Các chiều đánh giá bổ trợ

- L: mức độ từ/cụm xúc phạm trong cách dùng thực tế.
- A: cường độ công kích có hướng vào đối tượng (không chỉ có đại từ).
- C: dấu hiệu hạ thấp/làm nhục/kích động trong ngữ cảnh câu.
- T: mức độ rõ ràng của đe dọa/gây hại được thể hiện trong văn bản.
- U: bất định do thiếu ngữ cảnh/trích dẫn, không phải mức độc hại thấp.

Có thể gán 0–2 hoặc 0–4 cho từng chiều nếu đủ dữ liệu; không cần học bốn mô hình riêng ngay. Không dùng quy tắc cứ xuất hiện nhiều từ tục là tăng điểm tuyến tính. Những yếu tố dễ trùng lặp (L và C) cần đánh giá để tránh đếm hai lần.

### 12.3. Baseline 1: heuristic có quy tắc

Đề xuất baseline minh bạch dựa trên các cue được mô tả trong rubric: xác định mức theo tiêu chí từ nặng nhất thực sự được sử dụng, target, ngữ cảnh và dấu hiệu đe dọa. Một lựa chọn nghiên cứu là `s_raw = 100(0,25L + 0,25A + 0,30C + 0,20T)` với L,A,C,T ∈ [0,1]. Đây chỉ là trọng số giả thuyết, không phải tiêu chuẩn khoa học và không được dùng trực tiếp như điểm cuối nếu không có dữ liệu đánh giá. Điểm tối đa của T riêng lẻ chỉ 20, nên công thức có thể đánh giá thiếu nghiêm trọng. Nếu dùng, bổ sung cờ review đối với đe dọa rõ, có ngữ cảnh và đo false positives; so với rule-based ordinal đơn giản. Không tự đặt các thành phần bằng xác suất unrelated. Hệ số, ngưỡng và cách tính phải khai báo; chọn bằng train/dev, khóa trước test.

### 12.4. Phương án chính: học mức độ có thứ tự

Huấn luyện mô hình ordinal trên nhãn 0–4 do người đánh giá gán, ưu tiên ordinal logistic/cumulative link hoặc baseline LR đa lớp rồi so sánh. Cumulative formulation: `q_k=P(Y≥k|x), k=1..4`, yêu cầu `1≥q1≥q2≥q3≥q4≥0`. Mô hình dùng shared score và ordered thresholds (hoặc phương pháp bảo đảm monotonicity). Khi đó `p0=1−q1`, `pk=qk−q(k+1)` với k=1..3, `p4=q4`.

Score quy đổi từ kỳ vọng mức độ: `S=25∑_{k=0}^4 k·p_k = 25∑_{k=1}^4 q_k`. Đây là một index 0–100 theo các mức neo cách đều được đề xuất, không phải tỷ lệ phần trăm tác hại. Có thể hiển thị mức mode hoặc median theo mục tiêu loss và phân phối, cùng score. Đánh giá mức dự đoán bằng đúng phương pháp đã chốt. Nếu chỉ có nhãn cứng, điểm là 25×level (chỉ 5 giá trị), không bịa số lẻ. Không trộn mức ordinal dự đoán với xác suất nhãn ViHSD.

Ví dụ minh họa giả định: phân phối severity [0,02; 0,08; 0,55; 0,30; 0,05] cho kỳ vọng 2,28, score=57; mode=2. Kết quả là mức 2 với score quy đổi 57, không phải 57% khả năng độc hại. Có thể giữ phân phối để biểu thị bất định; không xem chênh lệch nhỏ giữa hai score là có ý nghĩa khoa học.

### 12.5. Đánh giá severity

- Human agreement: Krippendorff alpha ordinal trên tập overlap; báo trước/sau sửa guideline nếu có, số mẫu và cách xử lý missing.
- So sánh majority-level, heuristic/rule, multinomial LR, ordinal model. Chỉ thử PhoBERT severity khi có dữ liệu đủ và dev ổn định.
- MAE mức (0–4), QWK, Macro-F1, confusion matrix ordinal; phân tích lỗi lệch 1 mức vs lệch ≥2 mức và missed level 4. Nếu score gold được quy đổi từ nhãn mức, MAE 0–100 chỉ là biến đổi của MAE mức, không chứng minh độ chính xác thang liên tục.
- So độ ổn định giữa các nhóm hiện tượng, nhãn loại, độ dài, OOV; báo coverage khi abstain. Nếu người gán nhãn đồng thuận thấp, cải thiện rubric trước khi tuyên bố chấm điểm đáng tin cậy.

## 13. Giải thích kết quả

### 13.1. Ba lớp bằng chứng tách biệt

| Lớp | Phương pháp | Trả về |
|---|---|---|
| E1 — Bằng chứng văn bản | BIO tagger | Danh sách span và offset gốc, confidence nếu có ý nghĩa |
| E2 — Giải thích dự đoán classifier | LR feature contribution; NB log odds; optional SHAP/LIME/Integrated Gradients | Top đặc trưng ủng hộ và phản đối nhãn dự đoán, baseline/đơn vị |
| E3 — Giải thích mức độ/ngữ cảnh | Rule trace hoặc severity features + syntax cues | Mức, tín hiệu công kích/đe dọa/phủ định, cảnh báo thiếu ngữ cảnh |

Không được lấy E1 làm lý do chắc chắn của E2. Có thể classifier dựa trên đặc trưng khác; tagger chỉ cung cấp đoạn có dấu hiệu theo mô hình riêng. Không diễn giải attention trực tiếp là lời giải thích faithful.

### 13.2. Giải thích mô hình nền tảng theo bài giảng

LR: với lớp dự đoán c và lớp đối chiếu CLEAN, logit margin `b_c−b_clean + ∑(w_cj−w_clean,j)x_j`. Sắp theo contribution dương/âm; n-gram có thể chồng lấn nên không cộng tùy ý các điểm đã quy về token. Với Multinomial NB, log odds `log(P(c)/P(clean)) + ∑ count_j log(P(w_j|c)/P(w_j|clean))`. Ví dụ một feature có contribution +1,2 làm tăng logit margin 1,2 so với lớp đối chiếu, không phải tăng 120% mức độ.

Với FFNN/PhoBERT: optional SHAP/LIME/Integrated Gradients có baseline, phiên bản, tham số, thời gian xử lý; kiểm tra sự ổn định và giới hạn. Không dùng lời giải thích do LLM sinh tự do làm bằng chứng mô hình. Có thể sinh mẫu câu có kiểm soát:

> Mô hình dự đoán OFFENSIVE. Bộ định vị tìm thấy cụm "đồ ngu". Các đặc trưng góp phần tăng điểm nhãn là [...]. Hệ thống nhận thấy dấu hiệu hướng vào người đối diện. Mức độ dự kiến là 2 theo rubric; cần xem xét thêm nếu câu đang trích dẫn hoặc thiếu ngữ cảnh.

Mẫu chỉ điền dữ liệu thực có; nếu không xác định được target thì bỏ câu target hoặc ghi chưa xác định. Không suy đoán cảm xúc/ý định của người viết. Trường hợp model disagreement, giải thích rõ thay vì lấp đầy bằng template khẳng định.

### 13.3. Đánh giá chất lượng giải thích

- Plausibility: char/span F1 với gold ViHOS, human review về đúng đoạn và hợp lý của giải thích. Đánh giá cả câu CLEAN/trích dẫn để tránh highlight từ cấm như bằng chứng chắc chắn.
- Faithfulness: với LR/NB kiểm tra tổng contribution khớp logit/log odds; kiểm tra masking/perturbation top-k feature/token so với random hoặc bottom-k và đo thay đổi score lớp gốc. Masking có thể tạo văn bản ngoài phân bố, nên báo như phép kiểm chẩn đoán, không kết luận nhân quả tuyệt đối. Nếu so sánh raw feature và token mask phải nêu khác nhau.
- Completeness/sufficiency (tùy chọn): giữ riêng các từ giải thích, đo score thay đổi; ghi hạn chế do ngữ cảnh biến mất. Tách đánh giá classifier, span tagger và severity.
- Human review: chấm rubric đúng bằng chứng, phù hợp loại/mức, không tự bịa ngữ cảnh, dễ hiểu; ghi tỷ lệ và bất đồng. Không dùng gold span để sinh lời giải thích trên test như thể dự đoán.

## 14. Tổng hợp kết quả và đặc tả đầu ra

### 14.1. Ví dụ JSON (dữ liệu mô phỏng, không phải dự đoán thật)

```json
{
  "schema_version": "1.0",
  "text": "Mày là đồ ngu.",
  "normalized_text": "Mày là đồ ngu.",
  "classification": {
    "label": "OFFENSIVE",
    "probabilities": {"CLEAN": 0.03, "OFFENSIVE": 0.94, "HATE": 0.03},
    "calibrated": false
  },
  "severity": {
    "level": 2,
    "score_0_100": 57,
    "level_probabilities": [0.02, 0.08, 0.55, 0.30, 0.05],
    "method": "ordinal_expected_level",
    "rubric_version": "draft-v1"
  },
  "spans": [{"start": 7, "end": 13, "text": "đồ ngu"}],
  "syntax_cues": {"target_type": "person", "target_text": "Mày", "negation_scope": null},
  "sentiment": null,
  "explanation": {
    "span_evidence": "Bộ định vị xác định cụm đồ ngu.",
    "model_attribution": null,
    "severity_reason": "Dấu hiệu hạ thấp người đối diện theo rubric dự kiến."
  },
  "review": {"status": "needs_review", "reasons": ["context_unavailable"]},
  "is_demo": true
}
```

Tách rõ `probabilities`, `severity`, `spans`, `explanation`; trường chưa có dữ liệu là null. Trạng thái review không đồng nhất với nhãn toxicity. Ví dụ chỉ minh họa hợp đồng dữ liệu. Các confidence giả định chưa calibrate, không dùng làm ngưỡng thực tế.

### 14.2. Yêu cầu chức năng tối thiểu

| ID | Chức năng | Tiêu chí chấp nhận |
|---|---|---|
| F01 | Nhập văn bản và xác thực | Không phân tích input rỗng; xử lý Unicode, emoji, giới hạn độ dài công bố; không truncate âm thầm. |
| F02 | Chuẩn hóa/tách từ | Hiển thị bản gốc và bản chuẩn hóa, có offset mapping. |
| F03 | Phân loại độc hại | Nhãn theo schema; model version; xác suất/scores phân biệt rõ. |
| F04 | Đánh giá mức độ | Level/score theo rubric; có phương pháp tính và cảnh báo không chắc. |
| F05 | Toxic spans | Highlight đúng vị trí trong raw; không lỗi Unicode. |
| F06 | Giải thích | Tách bằng chứng, attribution, cue mức độ và giới hạn. |
| F07 | So sánh mô hình | Cùng input hiển thị NB/LR/FFNN hoặc kết quả mô hình đã huấn luyện. |
| F08 | Xem kết quả thực nghiệm | Bảng metric và confusion matrix từ script, có dataset/split version. |
| F09 | Phân tích hàng loạt CSV (tùy chọn) | Giữ id, text, status; CSV output và lỗi từng dòng, không lưu PII mặc định. |

Ứng dụng demo nên tối giản: Python + Streamlit hoặc CLI/notebook, tùy nhu cầu. FastAPI chỉ cần nếu muốn tách service. Không cần authentication, dashboard phức tạp, crawling, mobile app hay database lớn nếu không trực tiếp phục vụ bài toán NLP.

### 14.3. Cơ chế review

Nếu input không rõ tiếng Việt, bị cắt, thiếu ngữ cảnh nghiêm trọng, classifier confidence thấp hoặc model disagreement, ưu tiên review. Có thể tune threshold trên dev theo chi phí false negative/false positive đã xác định; báo coverage (tỷ lệ dự đoán không abstain) và risk trên phần được dự đoán. Không tự động ban tài khoản hoặc khẳng định hành vi nguy hiểm thực tế. Mức score cao chỉ là tín hiệu hỗ trợ.

## 15. Thiết kế thực nghiệm

### 15.1. Nguyên tắc chung

Chọn metric chính trước khi chạy test; cùng official split (hoặc split cố định sau dedup), cùng input/tokenization trừ biến đang thí nghiệm. Tune trên dev, test một lần theo protocol; nếu lặp lại nhiều lần vì chỉnh mô hình, tạo held-out mới hoặc ghi rõ exploratory. Lưu seed, code commit, dataset checksum, package versions, hyperparameters, runtime và phần cứng. Với mô hình ngẫu nhiên, chạy ít nhất 3 seed nếu tài nguyên cho phép; báo mean/std; dùng paired bootstrap CI khi so kết quả quan trọng. Không lấy điểm paper trên split khác làm so sánh trực tiếp.

### 15.2. Ma trận thực nghiệm theo câu hỏi nghiên cứu

| EXP | Thực nghiệm | Biến thay đổi / đối chứng | Chỉ số chính | Mức ưu tiên |
|---|---|---|---|---|
| E01 | Phân loại ViHSD | Majority, keyword, Bernoulli NB, Multinomial NB, LR | Macro-F1, per-class | Cốt lõi |
| E02 | Representation | LR count vs word TF-IDF vs word+char vs mean W2V/FastText | Macro-F1, OOV slice | Cốt lõi |
| E03 | Normalization | Raw vs rule vs rule+LM, giữ classifier cố định | ERR/accuracy, Macro-F1 | Cốt lõi |
| E04 | Language model | Uni/bi/tri, MLE/smoothing/interpolation | Perplexity cùng tokenization | Cốt lõi |
| E05 | Neural classifier | LR vs FFNN cùng features, optional CNN/BiLSTM/PhoBERT | Macro-F1, runtime | Cốt lõi FFNN; neural khác mở rộng |
| E06 | Sequence labeling | Dictionary vs HMM vs CRF; MEMM đối chứng | Char-F1, span-F1 | Cốt lõi HMM/CRF |
| E07 | Severity | Majority, rule, LR/ordinal | QWK, MAE level | Cốt lõi; tùy dữ liệu |
| E08 | Syntax | LR lexical vs +POS vs +dependency | Macro-F1, FPR trên hard subset | Cốt lõi quy mô nhỏ |
| E09 | Parsing algorithms | CFG/PCFG-CKY và CLE mini, test brute-force | Đúng cây/invariants; UAS/LAS nếu có gold | Minh chứng học thuật |
| E10 | Explanation | Span gold; contribution check; top-k masking vs random | Char-F1, score change, human review | Cốt lõi |
| E11 | Sentiment | NB/LR trên corpus sentiment; optional aux feature | Macro-F1 sentiment; toxicity FPR | Bổ trợ để bao phủ môn học |
| E12 | Robustness | Challenge pairs, OOV, slang, missing context | Recall/FPR từng nhóm, consistency | Cốt lõi |
| E13 | RNN LM | N-gram vs RNN next-token | PP, normalization accuracy | Mở rộng |
| E14 | Parser thực nghiệm | Arc scorer + CLE trên treebank | UAS/LAS tùy output | Mở rộng |
| E15 | Calibration | Raw vs calibrated class probability | Brier/ECE, coverage/risk | Bổ trợ |

Không cần chạy mọi tổ hợp tham số. Chọn một biến chính và một đối chứng cho từng RQ. Nếu không triển khai E13/E14, vẫn trình bày lý thuyết và giải thích giới hạn; không tuyên bố đã cài RNN LM/parser hoàn chỉnh. Thí nghiệm nhỏ E09 phải được tách rõ khỏi đánh giá hệ thống sản xuất.

### 15.3. Metric và cách đọc

| Bài toán | Metric | Ý nghĩa |
|---|---|---|
| Classification | Accuracy; Precision, Recall, F1 từng lớp; Macro-F1 | F1 = 2PR/(P+R); Macro trung bình không trọng số qua lớp; báo convention khi mẫu số 0. |
| Sentiment | Macro-F1, confusion matrix | Tách khỏi toxicity. |
| Embeddings | OOV rate/coverage, intrinsic cosine/human judgments tùy dữ liệu; extrinsic Macro-F1 | Độ gần nghĩa không tương đương độ độc hại. |
| LM | Perplexity | Thấp hơn thường tốt hơn trên cùng test/vocabulary/tokenization. |
| Normalization | Token accuracy, ERR | So với leave-as-is; ghi quy ước scorer. |
| POS | Token accuracy, OOV accuracy | Cần gold POS và thống nhất tokenizer. |
| Spans | Character-F1, exact span F1, token-F1 | Biên chính xác và vùng chồng lấp. |
| Constituency | Labeled bracket P/R/F1 nếu có gold | Cây toy chỉ kiểm thử logic. |
| Dependency | UAS, LAS | Gold head, relation; quy ước punctuation/tokenization. |
| Severity | MAE mức, QWK, Macro-F1, recall mức 4 | Lỗi có thứ tự, không đánh đồng khoảng cách mức. |
| Calibration | Brier, ECE | Xác suất có khớp tần suất thực tế không; nêu binning. |
| Explainability | Span agreement, logit reconstruction, perturbation, human review | Tách plausibility và faithfulness. |
| Robustness | FPR CLEAN hard, recall toxic OOV, paired consistency | Đánh giá các tình huống khó. |
| System | Latency p50/p95, tài nguyên | Cùng phần cứng/batch size, ghi điều kiện đo. |

Với bài toán binary toxicity bổ sung, gộp OFFENSIVE/HATE thành TOXIC theo mục đích đánh giá ViHSD, không thay nhãn 3 lớp khi huấn luyện. Với subset không có đủ lớp, báo metric phù hợp/support thay vì Macro-F1 không có ý nghĩa.

### 15.4. Bảng kết quả cần điền sau khi chạy (không điền số giả)

| Model | Dataset/split | Accuracy | Macro-F1 | F1 CLEAN | F1 OFF | F1 HATE | Latency | Ghi chú |
|---|---|---|---|---|---|---|---|---|
| Majority | ViHSD/test | — | — | — | — | — | — | Chưa chạy |
| Bernoulli NB | ViHSD/test | — | — | — | — | — | — | Chưa chạy |
| Multinomial NB | ViHSD/test | — | — | — | — | — | — | Chưa chạy |
| LR word | ViHSD/test | — | — | — | — | — | — | Chưa chạy |
| LR word+char | ViHSD/test | — | — | — | — | — | — | Chưa chạy |
| FFNN | ViHSD/test | — | — | — | — | — | — | Chưa chạy |
| PhoBERT (optional) | ViHSD/test | — | — | — | — | — | — | Chưa chạy |

Các bảng tương tự cho span, severity, LM, parser. Kết luận chỉ sau khi có số liệu thực, kể cả nếu mô hình đề xuất không vượt baseline. Giải thích mô hình tốt hơn ở metric nào, loại lỗi nào giảm hoặc tăng; tránh cherry-picking.

### 15.5. Kiểm thử tích hợp

Unit tests: Unicode offset, regex, token alignment, BIO validity, NB smoothing, Viterbi vs brute force, CLE invariants vs brute force, ordinal distribution tổng 1/monotonicity, score trong [0,100], attribution reconstruction. Integration tests: input raw → outputs có id/version, model disagreement, parser lỗi, input rỗng/dài, CSV có trường thiếu, emoji, span không liên tục. Regression tests: lưu các cặp challenge cố định, không dùng để tune test; nếu dùng để debug thì lập test độc lập khác.

## 16. Phân tích lỗi và tình huống khó

### 16.1. Challenge set đề xuất

| Hiện tượng | Ví dụ synthetic hoặc thiết kế cặp | Tiêu chí mong muốn |
|---|---|---|
| Tiêu cực nhưng CLEAN | Dịch vụ tệ / Người làm dịch vụ là đồ ngu | Phân biệt phê bình và công kích. |
| Phủ định | Bạn ngu / Tôi không nghĩ bạn ngu | Không chỉ dựa vào từ khóa, kiểm tra scope. |
| Trích dẫn | Nó gọi tôi là đồ ngu / Tôi gọi bạn là đồ ngu | Nhận diện vai trò phát ngôn theo guideline. |
| Biến thể | đồ ngu / đ.ồ n.g.u | Dự đoán tương đối ổn định, span raw đúng. |
| Không dấu | do ngu / đồ ngu | Không đánh đồng mọi câu không dấu với độc hại. |
| OOV từ/cụm | Thay bằng một cụm xúc phạm chưa có trong train | Đo recall trên tập độc lập, không cập nhật lexicon test. |
| Mỉa mai | Bạn giỏi quá / Bạn giỏi quá, làm gì cũng sai | Bất định khi ngữ cảnh không đủ. |
| Đe dọa | Tao sẽ đánh mày / Đừng đánh người khác | Cue nguy cơ không tự tăng mọi câu có động từ bạo lực. |
| Nhiều span | Hai cụm công kích cách nhau bởi từ nối | Định vị nhiều span, không gộp toàn câu. |
| Đại từ/nhóm | Cùng câu thay danh xưng, hành vi không đổi | Kiểm tra thiên lệch và false positive. |
| Emoji/tiếng Anh | Bình luận tiếng Việt xen emoji, từ tiếng Anh | Không crash, giữ thông tin. |
| Thiếu ngữ cảnh | "Đúng là giỏi!" | Không giả định mỉa mai, review nếu cần. |
| Dài/rỗng/URL | Input ngoài phạm vi | Trạng thái unsupported/invalid, không CLEAN giả. |

Challenge set cần nhãn độc lập, ghi các cặp có cùng câu gốc, dùng metric pair consistency khi gold cùng nhãn và sensitivity khi gold khác. Không dùng cặp ví dụ này làm tập test thực tế rồi báo kết quả như dữ liệu mạng xã hội.

### 16.2. Error analysis theo khung điểm

Chọn mẫu thật sau khi khóa kết quả test, bao gồm đúng và sai, không chỉ các trường hợp thuận lợi. Đề xuất 15–30 mẫu phân tích sâu, đủ đại diện từng nhãn và module, số lượng không phải yêu cầu chính thức từ slide. Với mỗi mẫu: raw/norm, gold/pred, confidence, severity gold/pred nếu có, span gold/pred, đặc trưng mô hình, cú pháp/cue, giả thuyết nguyên nhân và hướng sửa. So sánh mô hình đối chứng để xác định lỗi giảm do feature hay do thay model.

| Loại lỗi | Giả thuyết nguyên nhân | Hướng cải thiện cần thử |
|---|---|---|
| CLEAN → OFFENSIVE | Từ khóa phản cảm nằm trong trích dẫn/phủ định | Thêm context/syntax features; kiểm thử FPR. |
| OFFENSIVE → CLEAN | Biến thể/OOV, công kích ngầm | Char n-gram, FastText, normalization; OOV recall. |
| OFFENSIVE ↔ HATE | Định nghĩa nhãn khó, thiếu target | Kiểm tra guidelines và confusion; bổ sung examples train hợp lệ. |
| Span sai biên | Tokenizer/normalizer mismatch | Align offset; sửa BIO conversion. |
| Severity thấp hơn gold nhiều mức | Rubric/imbalance, cue đe dọa bị bỏ sót | Kiểm tra level 4 recall và annotation agreement. |
| Giải thích sai | Attribution không khớp span, parser sai | Tách nguồn evidence, dùng null nếu thiếu, kiểm tra contribution. |

Mẫu nhận xét minh họa (không phải lỗi đã quan sát): nếu câu "Đừng gọi người khác là đồ ngu" bị LR lexical gán OFFENSIVE, kiểm tra trọng số n-gram và span trước; nếu mô hình +syntax sửa đúng trên held-out, có thể ghi nhận bằng chứng cải thiện trong ví dụ đó, không kết luận mọi phủ định đã được xử lý.

## 17. Phạm vi triển khai và tiêu chí hoàn thành

### 17.1. Chốt hướng nghiên cứu đề xuất

**Hệ thống phân tích độc hại có thể giải thích, dựa trên các thuật toán NLP nền tảng, kết hợp biểu diễn vector và phân tích cấu trúc ngôn ngữ; đánh giá mức độ theo rubric độc lập, kiểm chứng bằng dữ liệu người gán.**

Điều này vừa bám sát CS221, vừa khai thác ba thành phần trong tên đề tài. Phạm vi sau là đề xuất để chốt, không phải những chức năng đã được nhóm xác nhận thực hiện.

| Nội dung | P0 — cần ưu tiên | P1 — bổ sung khi khả thi | P2 — ngoài phạm vi hiện tại |
|---|---|---|---|
| Ngữ liệu | ViHSD, ViHOS, audit 65 mẫu, guideline severity, split và dedup | ViCTSD, mở rộng severity/challenge | Crawling realtime |
| Tiền xử lý | Raw/norm, word+char, offset | ViLexNorm nâng cao | Chuẩn hóa đa ngôn ngữ toàn diện |
| Phân loại | NB, LR, FFNN | CNN/BiLSTM/PhoBERT | Ensemble phức tạp không có lợi ích đo được |
| Ngữ nghĩa vector | TF-IDF, cosine, Word2Vec/FastText comparison | PPMI-SVD đầy đủ, contextual analysis | Tự pretrain LLM |
| LM | N-gram smoothing, PP, chọn ứng viên | RNN LM | Sinh nội dung không liên quan |
| Sequence labeling | Dictionary, HMM/Viterbi, CRF, BIO | MEMM; neural tagger | Multi-task architecture phức tạp |
| Cú pháp | POS/dependency feature extraction, mini CFG/PCFG-CKY, CLE demo | Train arc scorer + CLE trên UD | Tự xây treebank lớn |
| Mức độ | Rubric, pilot, rule baseline và đánh giá; ordinal nếu data đủ | Học ordinal mở rộng, calibration severity | Điểm continuous chính xác tuyệt đối |
| Giải thích | Spans + NB/LR contribution + template | SHAP/LIME/IG | LLM giải thích tự do không kiểm chứng |
| Sản phẩm | Demo text analysis + model results, reproducibility | Batch CSV, dashboard nhẹ | Mạng xã hội hoàn chỉnh |

Không đẩy toàn bộ P0 thành yêu cầu chất lượng sản xuất. Các nội dung LM/CKY/CLE/POS có thể hoàn thành ở mức notebook thực nghiệm riêng nếu có câu hỏi, ví dụ và đánh giá rõ; tích hợp khi chứng minh hữu ích. Nếu chưa đủ nhãn severity, vẫn cần baseline rubric, pilot và báo cáo giới hạn; không bỏ chức năng mức độ hoặc thay bằng confidence.

### 17.2. Checklist nghiệm thu học thuật và kỹ thuật

- [ ] Mô tả bài toán, nhãn, phạm vi và RQ; phân biệt toxicity/sentiment/severity/confidence.
- [ ] Đọc guideline và kiểm tra giấy phép dữ liệu; thống kê thật, dedup/split, phân tích thủ công 60–70 mẫu.
- [ ] Tiền xử lý giữ văn bản gốc và mapping; đánh giá trước/sau normalization.
- [ ] So sánh NB, LR, FFNN; chọn representation có căn cứ; biểu diễn vector/cosine bằng ví dụ thật.
- [ ] N-gram LM có smoothing, perplexity và thí nghiệm normalization; trình bày RNN LM nếu mở rộng.
- [ ] HMM/Viterbi và CRF hoặc tương đương đã đánh giá trên span; giải thích MEMM/label bias và thử nghiệm nếu đủ điều kiện.
- [ ] Có minh họa CFG/PCFG, CKY và Chu–Liu–Edmonds; sử dụng cú pháp/POS trong một thực nghiệm downstream hoặc nêu rõ hạn chế nếu không khả thi.
- [ ] Severity rubric, dữ liệu pilot, agreement, baseline/ordinal assessment và chỉ số phù hợp; score không phải xác suất toxicity.
- [ ] Giải thích có span/feature evidence, kiểm tra offset và tính nhất quán.
- [ ] Test độc lập, bảng kết quả, confusion matrix, ablation, OOV/hard cases; nhận xét các mẫu đúng/sai.
- [ ] Source code, dataset hoặc quy trình tải/tạo hợp pháp, config, model artifacts/ hướng dẫn tái lập khớp báo cáo.
- [ ] Demo đầu vào/đầu ra và giới hạn; không bịa score, không tự động kết luận về tác giả.

## 18. Cấu trúc mã nguồn, báo cáo và sản phẩm

### 18.1. Công nghệ ưu tiên

Python; Pandas/NumPy cho dữ liệu; Scikit-learn cho NB/LR/MLP, evaluation; Gensim cho Word2Vec/FastText; NLTK hoặc code Python cho n-gram/CFG; sklearn-crfsuite hoặc tương đương cho CRF; PyTorch nếu neural; parser tiếng Việt với tagset được ghi rõ; NetworkX chỉ để đối chiếu CLE; Streamlit/CLI làm demo. Hugging Face Transformers/PhoBERT là tùy chọn. Các thư viện được đề cương nêu là ví dụ, không nhất thiết dùng đủ mọi thư viện trong một module. Chốt phiên bản tương thích sau khi kiểm tra môi trường, không mặc định tên thư viện đồng nghĩa thuật toán đã được cài đúng.

### 18.2. Cấu trúc repository đề xuất

```text
project/
├── README.md
├── requirements.txt (hoặc lockfile)
├── configs/
├── data/
│   ├── README.md              # nguồn, điều khoản, checksum, hướng dẫn lấy dữ liệu
│   ├── annotation_guideline.md
│   ├── annotation_audit.csv    # nếu được phép chia sẻ
│   └── manifests/              # split ids, phiên bản, thống kê
├── src/
│   ├── preprocessing/         # normalization, tokenization, offset alignment
│   ├── features/              # tfidf, embeddings, POS/dependency
│   ├── language_model/        # n-gram, smoothing, candidate ranking
│   ├── classification/        # NB, LR, FFNN, optional pretrained
│   ├── sequence_labeling/     # BIO, HMM, Viterbi, CRF, optional MEMM
│   ├── parsing/               # parser adapter, CKY demo, CLE decoder
│   ├── severity/              # rubric, baseline, ordinal
│   ├── explainability/        # spans, feature attribution, templates
│   ├── pipeline/
│   └── evaluation/
├── notebooks/                 # EDA và ví dụ lý thuyết từ corpus
├── experiments/               # scripts, logs, bảng kết quả từ run thật
├── tests/
├── app/                       # demo tối giản
└── report/
```

Không commit dữ liệu hạn chế quyền, thông tin cá nhân, checkpoint quá lớn hoặc secret. Lưu checksum và hướng dẫn tái lập theo điều khoản; nếu giảng viên cần data mà không được phân phối công khai, xin hướng dẫn nộp qua kênh được phép. Báo cáo phải khớp tên model, phiên bản split, log kết quả và code thực tế.

### 18.3. Cấu trúc báo cáo đề xuất theo khung điểm

| Phần | Nội dung |
|---|---|
| 1. Giới thiệu | Bài toán, thách thức tiếng Việt, mục tiêu, phạm vi và RQ (2đ). |
| 2. Ngữ liệu | Nguồn, EDA, phân tích thủ công, guideline/annotation, split và đạo đức (2đ). |
| 3. Cơ sở lý thuyết và phương pháp | NB, LR, FFNN, vector, LM, HMM/MEMM/CRF, CFG/CKY/CLE và đề xuất severity/XAI; ví dụ thực từ corpus (2đ). |
| 4. Cài đặt và thực nghiệm | Pipeline, model/config, metric, baseline, kết quả/ablation, demo (2đ). |
| 5. Nhận xét | Phân tích mẫu đúng/sai, limitations, bias, kết quả trả lời RQ (2đ). |
| 6. Kết luận | Đóng góp thực tế, nội dung chưa làm và hướng phát triển. |
| Phụ lục | 65 mẫu audit, guideline, ví dụ toán/decoder, cấu hình, nguồn code/data hợp pháp, bảng kết quả chi tiết. |

Các mốc 2đ là ánh xạ tiêu chí slide [T02], không phải phân bổ số trang hay quy định cấu trúc báo cáo chính thức. Ưu tiên lượng minh chứng nghiên cứu hơn độ dài báo cáo.

## 19. Rủi ro và quyết định cần xác nhận

| Rủi ro | Hệ quả | Phương án giảm thiểu |
|---|---|---|
| Thiếu ngữ liệu severity | Điểm 0–100 thiếu căn cứ | Pilot, ordinal rubric, heuristic có kiểm chứng, báo giới hạn; không quy đổi nhãn loại. |
| ViHSD/ViHOS overlap | Test leakage, kết quả ảo | Dedup cross-source, group split, ghi provenance. |
| Mất cân bằng nhãn | Accuracy cao giả tạo | Macro-F1, per-class recall, train-only weighting. |
| Lexical normalization đổi nghĩa | False positive/negative, mất offset | Hai luồng raw/norm, rank ứng viên, giữ nguyên khi mơ hồ, kiểm tra offset. |
| Parser học miền tin tức | Cú pháp sai trên bình luận | Audit, ablation, fallback unknown; không ép kết luận từ parser. |
| Cú pháp/LM không cải thiện | Tăng độ phức tạp | Giữ thí nghiệm riêng, báo negative results, chọn pipeline theo dev. |
| Giải thích sai căn cứ | Người dùng tin nhầm | Tách span và attribution, kiểm tra trace, không sinh lý do khi thiếu dữ liệu. |
| Mỉa mai và ngữ cảnh thiếu | Dự đoán không ổn định | Challenge set, abstention; không cam kết xử lý hoàn toàn. |
| Dữ liệu hạn chế giấy phép/PII | Không thể chia sẻ code+data hợp lệ | Xác minh điều khoản, ẩn danh, manifests/hướng dẫn truy cập. |
| Quá nhiều thuật toán | Không đủ chiều sâu | Ưu tiên nhóm P0, chọn baseline/đối chứng phù hợp; module không cần thiết làm notebook. |

**Quyết định đề xuất trước khi code:** giữ nhãn ViHSD cho phân loại; rubric severity 5 mức độc lập; ViHOS cho span; LR word+char làm baseline mạnh dễ giải thích; FFNN theo đề cương; HMM/CRF cho sequence; N-gram LM cho chuẩn hóa; POS/dependency làm feature; CKY/CLE minh chứng thuật toán có kiểm thử. PhoBERT và ordinal neural nâng cao phụ thuộc nguồn lực/ngữ liệu.

**Thông tin đã đủ để brainstorm và đặc tả nghiên cứu.** Chưa đủ để xác nhận dataset đã truy cập hợp pháp, chất lượng gán nhãn, cấu hình tài nguyên huấn luyện, quy mô deadline hoặc yêu cầu riêng của giảng viên ngoài các file. Không cần thêm giáo trình ở bước này. Những điểm cần xác nhận khi triển khai: giấy phép và split corpus; rubric severity sau pilot; giảng viên có yêu cầu cài đặt tất cả thuật toán hay chỉ cần vận dụng có minh chứng; phạm vi RNN LM/parser tự huấn luyện; môi trường chạy. Không thay thế đề cương bằng các đề xuất mở rộng của tài liệu này.

## 20. Tài liệu tham khảo

### 20.1. Tài liệu môn học do người dùng cung cấp

| Mã | Tệp PDF (trang PDF tính từ 1) | Nội dung đã đối chiếu |
|---|---|---|
| T01 | `CS221.P21_.pdf` (6 tr.) | Đề cương CS221, CLO tr. 3, kế hoạch giảng dạy tr. 4–5, đánh giá tr. 6. |
| T02 | `CS221-BUOI01-01.pdf` (25 tr.) | Mục tiêu tr. 4, thứ tự nội dung tr. 6, đánh giá tr. 16, khung điểm/quy định tr. 19–25. |
| T03 | `CS221-BUOI01-02.pdf` (30 tr.) | Giới thiệu NLP, sự mơ hồ, cơ sở ngôn ngữ học, bài toán/ứng dụng. |
| T04 | `CS221-02-01.pdf` (62 tr.) | Phân tích ý kiến, Bayes, Bernoulli/Multinomial NB, đánh giá. Tiêu đề slide gọi là Chương 1. |
| T05 | `3_classification_2.pdf` (51 tr.) | David Bamman, Lecture 3: Text classification 2, 28/01/2020. NB, LR, features, SGD, L1/L2. |
| T06 | `4_classification_3.pdf` (59 tr.) | Bamman, Lecture 4: Text classification 3, 30/01/2020. LR, FFNN, activation, regularization, CNN. |
| T07 | `8_vector_semantics.pdf` (59 tr., PDF ảnh) | Bamman, Lecture 8, 13/02/2020. Distributional semantics, TF-IDF, PMI, SVD, embeddings. |
| T08 | `9_embeddings_2.pdf` (77 tr.) | Bamman, Lecture 9, 18/02/2020. FastText, RNN/BiRNN, attention, ELMo/BERT. |
| T09 | `6_LM_1.pdf` (65 tr., PDF ảnh) | Bamman, Lecture 6, 06/02/2020. N-gram, MLE, perplexity, smoothing/interpolation. |
| T10 | `7_LM_2.pdf` (58 tr., PDF ảnh) | Bamman, Lecture 7, 11/02/2020. Log-linear/Neural LM, RNN, character LM. |
| T11 | `10_POS.pdf` (75 tr.) | Bamman, Lecture 10, 20/02/2020. POS, sequence labeling, HMM, Viterbi. |
| T12 | `11_hmm_memm.pdf` (74 tr., PDF ảnh) | Bamman, Lecture 11, 25/02/2020. HMM, MEMM, label bias, CRF, forward/Viterbi. |
| T13 | `13_syntax.pdf` (77 tr., PDF ảnh) | Bamman, Lecture 13, 03/03/2020. Constituency, CFG/PCFG, treebanks. |
| T14 | `14_phrase_structure_parsing.pdf` (89 tr.) và `14_phrase_structure_parsing (1).pdf` (89 tr.) | Bamman, Lecture 14, 05/03/2020. PCFG, CNF, CKY, lexicalization, neural parsing. Hai tệp trùng nội dung byte-for-byte. |
| T15 | `17_dependency_parsing.pdf` (60 tr., PDF ảnh) | Bamman, Lecture 17, 19/03/2020. Transition/graph-based, MST, structured perceptron. |
| T16 | `Chu-Liu-Edmonds.pdf` (54 tr.) | Sam Thomson, University of Washington, 22/02/2017. Graph-based dependency, CLE contracting/expanding, arc scoring/learning. |

### 20.2. Nguồn nghiên cứu ngoài bài giảng (đề xuất để tải/đọc tiếp)

- [R01] Luu, S. T., Nguyen, K. V., & Nguyen, N. L.-T. (2021). *A large-scale dataset for hate speech detection on Vietnamese social media texts*. IEA/AIE. Dataset card: https://huggingface.co/datasets/uitnlp/vihsd . Danh mục UIT NLP: https://sites.google.com/uit.edu.vn/uit-nlp/datasets
- [R02] Hoang, P. G., Luu, C. D., Tran, K. Q., Nguyen, K. V., & Nguyen, N. L.-T. (2023). *ViHOS: Hate Speech Spans Detection for Vietnamese*. EACL, 652–669. https://aclanthology.org/2023.eacl-main.47/ (trang bài báo có dữ liệu đi kèm). DOI: 10.18653/v1/2023.eacl-main.47.
- [R03] Nguyen, L. T., Nguyen, K. V., & Nguyen, N. L.-T. (2021). *Constructive and Toxic Speech Detection for Open-domain Social Media Comments in Vietnamese*. IEA/AIE. Danh mục và điều kiện nhận corpus: https://sites.google.com/uit.edu.vn/uit-nlp/datasets
- [R04] Nguyen, T.-N., Le, T.-P., & Nguyen, K. (2024). *ViLexNorm: A Lexical Normalization Corpus for Vietnamese Social Media Text*. EACL, 1421–1437. https://aclanthology.org/2024.eacl-long.85/ ; repository: https://github.com/ngxtnhi/ViLexNorm
- [R05] Nguyen, K. V., Nguyen, V. D., Nguyen, P. X.-V., Truong, T. T.-H., & Nguyen, N. L.-T. (2018). *UIT-VSFC: Vietnamese Students’ Feedback Corpus for Sentiment Analysis*. KSE, 19–24. https://doi.org/10.1109/KSE.2018.8573337 ; https://huggingface.co/datasets/uitnlp/vietnamese_students_feedback
- [R06] Universal Dependencies. *UD Vietnamese VTB*. https://universaldependencies.org/treebanks/vi_vtb/index.html ; https://github.com/UniversalDependencies/UD_Vietnamese-VTB
- [R07] Nguyen, D. Q., & Nguyen, A. T. (2020). *PhoBERT: Pre-trained language models for Vietnamese*. Findings of EMNLP. https://aclanthology.org/2020.findings-emnlp.92/ ; https://github.com/VinAIResearch/PhoBERT
- [R08] Jurafsky, D., & Martin, J. H. *Speech and Language Processing*, draft. Giáo trình được đề cương nêu; https://web.stanford.edu/~jurafsky/slp3/ . Dùng để đọc sâu khi triển khai, không coi phiên bản web hiện tại là nội dung chính thức của lớp.

Nguồn ngoài được sử dụng để xác nhận lựa chọn ngữ liệu và mô hình, không thay thế các bài giảng. Chưa thực hiện training, tải corpus, kiểm tra license toàn diện, hay chạy benchmark trong giai đoạn brainstorm.

---

**Kết luận:** Đề tài nên được thực hiện như một nghiên cứu NLP có thể tái lập: dữ liệu rõ ràng → mô hình nền tảng → cải thiện có giả thuyết → đánh giá mức độ độc lập → định vị và giải thích bằng chứng → phân tích lỗi. Điểm nhấn nằm ở khả năng kiểm chứng bằng thực nghiệm trên tiếng Việt, không phải số lượng công nghệ hoặc độ đẹp của giao diện.
