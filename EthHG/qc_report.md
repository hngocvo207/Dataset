# Báo cáo kiểm tra chất lượng EthHG — cửa sổ chính 01–12/2023

| Mục | Nội dung |
|---|---|
| Trạng thái | **Nháp, chờ mentor duyệt** (SOP Mục 7: duyệt trước khi bàn giao) |
| Ngày | 15/12/2026; cập nhật 16/12/2026 (#8, xác nhận #10/#25, soát `method_groups` và `contract_clusters`) |
| Bản dữ liệu | `graph/v1/main`, SOP v0.5-bq; phiên bản file và truy vấn ghi trong `manifest.json` |
| Cửa sổ OOT 2024 | Tạm hoãn, nên báo cáo chỉ có một cột |

## 1. Kết luận

Dữ liệu dùng được để đo dị nhãn và dựng đặc trưng. Trong 28 mục kiểm tra:

- **3 mục không đạt:** #10 và #25 (cùng một nguyên nhân: 909 seed cô lập, nay đã xác nhận bằng BigQuery), #26 (khớp bậc × tháng). Cả ba đã có cách xử lý, nêu ở Mục 3.
- **1 mục không áp dụng:** #17, vì OOT tạm hoãn.
- #8 (đối chiếu 20 địa chỉ với explorer) đã làm ngày 16/12 và **đạt**: không thiếu cạnh nào.
- Các mục còn lại đạt, hoặc là mục chỉ báo cáo.

**Cần mentor quyết định:** Mục 6.

## 2. Bảng kiểm tra

| # | Kiểm tra | Ngưỡng | Kết quả | Đánh giá |
|---|---|---|---|---|
| 1 | Định dạng địa chỉ | 100% | 0 địa chỉ sai | Đạt |
| 2 | `ts` trong cửa sổ | 100% | 0 cạnh ngoài cửa sổ | Đạt |
| 3 | `(tx_hash, sub_id, etype)` không trùng | 0 | 0 | Đạt |
| 4 | Trace gốc so với số giao dịch | Lệch < 1% | Lệch 0 ở cả hai ngày thử (1.224.101 và 1.137.118) | Đạt |
| 5 | Số node | 1–3 triệu | 2.671.855 | Đạt |
| 6 | `contract_other` / tổng contract | < 50% | 27,24% của 223.093 contract | Đạt |
| 7 | Số seed | Báo cáo | 2.531 phish, 253.100 không nhãn (1:100) | Báo cáo |
| 8 | Đối chiếu explorer, 20 địa chỉ | Thiếu ≤ 20% mỗi loại cạnh | Thiếu 0 trên 4.779 mục explorer có đối tác trong `node_set`; chi tiết ở Mục 4 | Đạt |
| 9 | Phân bố `etype` | Không loại nào > 90% | Lớn nhất `erc20_transfer` 39,33% | Đạt |
| 10 | Mọi node có ít nhất 1 cạnh sạch | 100% | 909 node không có, đều là seed (7 phish); chỉ giao dịch với `0x0` | **Không đạt** |
| 11 | Node ủy quyền EIP-7702 | 0 | 0 | Đạt |
| 12 | Cạnh rác theo lý do | Báo cáo | Cạnh token rác 10,88% trên toàn cửa sổ; chi tiết ở Mục 4 | Báo cáo |
| 13 | Độ chính xác đánh dấu rác (7f vòng 3) | ≥ 90% mỗi lý do | Mạo danh 97/100 (cận dưới CP 0,915); airdrop 0,965 có trọng số | Đạt |
| 14 | Nhãn theo nguồn | Báo cáo | Seed phish: ScamSniffer 2.497, MulDiGraph/B4E 34 | Báo cáo |
| 15 | Độ phủ `method_groups.csv` | ≥ `METHOD_COVERAGE` | 0,9003 | Đạt |
| 16 | Event `unparsed` | < 1% | 1 trên khoảng 436 triệu | Đạt |
| 17 | Chồng lấn hai cửa sổ | 0 | — | Không áp dụng |
| 18 | Soát tay token giả | Không có token thật bị đánh dấu giả | 199 token đầu bảng đã soát, 82 token được soát lại | Đạt |
| 19 | `first_seen_global` đủ và hợp lệ | 100% | 0 giá trị thiếu, 0 giá trị muộn hơn mốc trong cửa sổ | Đạt |
| 20 | Seed hub; độ phủ poisoning | Báo cáo | 56 seed hub (10 phish); 18.904 địa chỉ poisoning trong đồ thị, 132.215 cạnh | Báo cáo |
| 21 | Nhãn phish theo nguồn × cohort | Báo cáo | ScamSniffer 2.686 mới / 26 cũ; MulDiGraph/B4E 47 mới / 95 cũ | Báo cáo |
| 22 | Seed thuộc cohort | 100% | 0 seed ngoài cohort | Đạt |
| 23 | Tuổi tài khoản tại cuối cửa sổ | Báo cáo | Trung vị 279 ngày (phish), 216 ngày (không nhãn) | Báo cáo |
| 24 | Tuổi theo định nghĩa cũ và mới | Báo cáo | 3 phish rời cohort, 0 vào. Mốc cũ là lượt nhận token ở 5,27% phish và 15,4% không nhãn | Báo cáo |
| 25 | Seed hub; `q10_isolated_seeds` | 0 | 909 seed cô lập; 18.367 node chỉ vào qua mẫu của seed hub | **Không đạt** |
| 26 | `frac_pos_with_5x` | ≥ 0,9 | 0,80 (tháng) / 0,79 (quý) / 0,86 (quý, bin đôi) | **Không đạt** |
| 27 | Phish đã bị gắn nhãn trước cửa sổ | Báo cáo | 317 trước, 30 trong cửa sổ, 2.184 không rõ ngày | Báo cáo |
| 28 | Parquet khớp BigQuery | `ok = true` | Đạt; `node_id` duy nhất, mọi đầu mút cạnh có trong `nodes` | Đạt |

## 3. Các mục không đạt

### #10 và #25: 909 seed cô lập

**Nguyên nhân.** `06a` và `06b` loại địa chỉ `0x0` khỏi tập node, còn mọi láng giềng khác của seed thường đều được giữ. Vì vậy các seed này chỉ giao dịch với `0x0` (mint hoặc burn token).

**Đã xác nhận bằng BigQuery** (16/12, `scripts/19_qc10_isolated_cause.py`, kết quả `qc/19_qc10_isolated_cause.json`, 180 GB). Truy vấn đếm sự kiện của 909 seed trong `ev_window`, chia theo đối tác và theo sạch/rác:

| Đại lượng | Giá trị |
|---|---|
| Seed có sự kiện trong cửa sổ | 909/909 |
| Seed có sự kiện sạch với địa chỉ khác `0x0` | **0** |
| Sự kiện sạch với `0x0` | 2.234, trong đó 2.227 là chuyển token (mint/burn) |
| Sự kiện sạch với chính nó | 0 |
| Sự kiện rác | 160 |

**Xử lý.** Loại khỏi cả bốn tập, ghi `split = excluded` trong `split/seeds.parquet`: 7 phish (0,28% số phish) và 902 không nhãn. Còn 2.524 phish và 252.198 không nhãn.

**Hệ quả phải ghi trong bài báo.** Cạnh mint/burn với `0x0` vắng mặt ở *mọi* node, không riêng 909 seed này.

### #26: không đủ ứng viên khớp bậc

Đã có quyết định D11: báo cáo AUROC phân tầng theo bậc × tháng thay cho ghép cặp.

## 4. Số liệu bổ sung

**Cạnh rác được giữ trong `edges_junk`** (5.630.456 cạnh):

| Lý do | Số cạnh |
|---|---|
| `mass_airdrop` | 3.019.141 |
| `zero_value_token` | 1.195.381 |
| `zero_eth` | 515.433 |
| `impersonation_token` | 414.512 |
| `fake_token` | 299.626 |
| `poison_lookalike` | 132.215 |
| `dust_eth` | 54.148 |

**Kết quả #8** (`scripts/19_qc8_crosscheck.py`, `qc/19_qc8_result.json`, `qc/19_qc8_by_address.csv`). Etherscan web chỉ hiện 25 giao dịch gần nhất và không lọc được theo cửa sổ, nên số đếm lấy từ API tương thích Etherscan của **Routescan**, một indexer độc lập với BigQuery. Với mỗi địa chỉ, lấy mọi giao dịch, giao dịch nội bộ và chuyển token trong block 16.308.190–18.908.894, giữ mục có đối tác trong `node_set` (đồ thị chỉ giữ cạnh có cả hai đầu trong `node_set`), rồi tìm cạnh tương ứng trong `edges_clean` ∪ `edges_junk` theo `tx_hash` và hai đầu mút.

| Loại cạnh | Mục explorer, đối tác trong `node_set` | Có trong đồ thị | Thiếu |
|---|---|---|---|
| Giao dịch (`eth_transfer`, `call_*`, `create`) | 2.322 | 2.322 | 0% |
| `internal` | 627 | 627 | 0% |
| `erc20_transfer` | 1.534 | 1.534 | 0% |
| `nft_transfer` | 296 | 296 | 0% |

Chiều ngược lại: 11 trên 4.790 cạnh của đồ thị không có ở Routescan. Cả 11 là chuyển ETH nội bộ từ Uniswap V2 Router 2 tới cùng một địa chỉ không nhãn. Đã mở một giao dịch trên Etherscan web: khoản 0,30488 ETH có thật, nên đây là chỗ Routescan bỏ sót, không phải lỗi đồ thị.

**Chia tập theo thời điểm xuất hiện** (`qc/12_split_summary.json`). Cả 4 kiểm tra rò rỉ thời gian đều bằng 0.

| Tập | Phish | Không nhãn | Tỉ lệ phish | Mốc t\* (UTC) |
|---|---|---|---|---|
| train | 1.795 | 127.293 | 1,39% | 30/05/2023 14:24 |
| val | 169 | 18.272 | 0,92% | 30/06/2023 15:56 |
| test | 359 | 36.524 | 0,97% | 31/08/2023 23:59 |
| test_late | 201 | 70.109 | 0,29% | 31/12/2023 23:59 |

`test_late` tách riêng vì nhãn cuối năm chưa chín: số phish trên 100 nghìn EOA mới giảm từ 8,79 (tháng 8) xuống 4,79 (tháng 9) và 0,04 (tháng 12). Điểm số trên tập này không so trực tiếp với test.

## 5. Soát `method_groups` và `contract_clusters` (16/12/2026)

Bằng chứng: contract đích nhiều lượt gọi nhất của mỗi methodId trong `e_tx` và loại node của mỗi cụm trong `nodes_final` (`scripts/20_review_evidence.py`, 17 GB), tên contract đã verify trên Routescan và name tag trên Etherscan web (`scripts/20_contract_names.py`). Quyết định và lý do từng dòng nằm trong `scripts/20_apply_review.py`, `qc/20_method_review.csv` và `qc/20_cluster_review.csv`. Hai file `maps/` đã được cập nhật; không còn dòng `needs_review`.

**75 methodId:** 9 dòng đổi nhóm, 66 dòng giữ nguyên.

| methodId | Đích chính | Nhóm cũ → mới |
|---|---|---|
| `0x9a1fc3a7` | Blur.io: Marketplace (99,8%) | `swap` → `nft_ops` |
| `0x760f2a0b` | Reservoir router (sàn NFT tổng hợp) | `swap` → `nft_ops` |
| `0x84bb1e42` | thirdweb DropERC721 (claim là mint NFT) | `other` → `nft_ops` |
| `0xb089fef4` | 1inch: Labs Resolver | `other` → `swap` |
| `0x75713a08` | Banana Gun: Router 2 | `other` → `swap` |
| `0xded9382a` | `removeLiquidityETHWithPermit` tại router Uniswap V2/SushiSwap | `approve_permit` → `deposit_withdraw` |
| `0xcaa5c23f`, `0xc032dc30`, `0x16b01148` | `multicall`/`execute` chung tới contract bot chưa verify | `swap` → `other` |

Các dòng giữ nguyên gồm router DEX (Uniswap V2/Universal Router, Balancer, UniswapX), Seaport, ENS, ApeCoinStaking và các hàm claim. Trong 37 selector không tra được chữ ký, 2 đã đổi sang `swap` nhờ biết contract đích (1inch Resolver, Banana Gun). 35 selector còn lại giữ `other`: đích là contract chưa verify, phần lớn là bot có 1–6 người gửi, hoặc là dữ liệu inscription gửi tới EOA.

**70 cụm contract:** 12 cụm được đặt tên, gồm 9 cụm `smart_wallet` (Forwarder, UserWallet, BitGo WalletSimple, DSProxy, Sweeper, CircleDeposit; tính cả cụm SmartAccountProxy đã có tên), 2 cụm `dex` (pool Uniswap V3 và PancakeSwap V3, vốn đã là `dex` theo quy tắc 3b) và 1 cụm `nft` (Rarible ERC-1155). 58 cụm còn lại không đặt tên: proxy (loại phụ thuộc implementation), bot, staking, vesting, presale. Riêng 10 cụm là **mẫu contract lừa đảo** (UniswapFrontrunBot, ClaimRewards, SecurityUpdates, Fintoch...) cũng giữ `contract_other`, vì một loại "drainer" suy từ interface gần như là nhãn và dễ gây rò rỉ.

**Ảnh hưởng nếu dựng lại từ `09d`** (`qc/20_review_impact.json`). Đồ thị v1 được dựng bằng bản map trước khi soát; hash bản đó ghi ở `maps_after_stage_c` trong `manifest.json`.

| Đại lượng | Giá trị |
|---|---|
| Cạnh đổi `etype` | 1.210.150, tức 0,81% cạnh `call_*` và 0,24% cạnh sạch |
| Chuyển nhiều nhất | `call_swap` → `call_nft_ops`: 782.485 cạnh |
| Node đổi `ntype` | 1.875 (1.870 sang `smart_wallet`, 5 sang `nft`) |
| `contract_other` / tổng contract (QC #6) | 27,24% → 26,40% |

## 6. Điểm cần mentor quyết định hoặc soát

1. **Duyệt cách xử lý #10/#25:** loại 909 seed, không chạy lại BigQuery. Nguyên nhân đã được xác nhận (Mục 3).
2. **Duyệt cách làm #8:** số đếm lấy từ API Routescan thay cho Etherscan web, và một giao dịch đã được mở trên Etherscan web để đối chiếu (Mục 4).
3. **Duyệt kết quả soát ở Mục 5,** và chọn thời điểm áp dụng: dựng lại ngay từ `09d` (BigQuery cộng xuất và tải lại khoảng 136 GB, sau đó phải chạy lại G0), hoặc gộp vào lần dựng sau. Ảnh hưởng chỉ khoảng 0,24% cạnh sạch, nên đề xuất gộp vào lần dựng sau. Cho đến lúc đó, kết quả theo từng loại `call_*` trên v1 vẫn dùng bản map cũ.
4. **Hạ tầng chung giữa các tập:** nhóm lớn nhất gồm 1.765 trong 1.948 phish có hạ tầng chung. 264 trong 359 phish của test dùng chung hạ tầng với train, nên điểm test một phần đo khả năng nhận lại nhóm cũ. Nên báo riêng 95 phish còn lại; cột `infra_shared_with_train` trong `split/seeds.parquet` đã đánh dấu sẵn (val: 44, test: 95, test_late: 106 phish không dùng chung).
5. **32.239 proxy** chưa tìm được contract đích, giữ ở loại hiện tại.
