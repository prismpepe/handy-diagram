import generators2 as G2
import sql_er

DDL = """
-- 顧客と注文
CREATE TABLE customers (
  id INT NOT NULL AUTO_INCREMENT COMMENT '顧客ID',
  name VARCHAR(100) NOT NULL,
  email varchar(255) UNIQUE,
  PRIMARY KEY (id)
);
CREATE TABLE `orders` (
  id BIGINT PRIMARY KEY,
  customer_id INT NOT NULL,
  coupon_id INT,
  total NUMERIC(10,2) DEFAULT 0,
  CONSTRAINT fk_c FOREIGN KEY (customer_id) REFERENCES customers (id),
  FOREIGN KEY (coupon_id) REFERENCES coupons(id)
);
CREATE TABLE order_items (
  order_id BIGINT NOT NULL REFERENCES orders(id),
  item VARCHAR(50),
  PRIMARY KEY (order_id, item)
);
"""


def test_ddlを表の行にする():
    text, warns, n = sql_er.ddl_to_table(DDL)
    assert n == 3
    rows = [l.split("\t") for l in text.split("\n")]
    assert rows[0][0] == "エンティティ"
    by = {(r[0], r[2]): r for r in rows[1:] if r[2]}
    assert by[("customers", "id")][1:5] == ["INT", "id", "主キー", "顧客ID"]
    assert by[("customers", "email")][3] == "一意"
    assert by[("orders", "total")][1] == "NUMERIC(10,2)"
    assert by[("orders", "customer_id")][3] == "外部キー"
    assert by[("order_items", "order_id")][3] == "主キー, 外部キー"


def test_ddl_外部キーの関係():
    text, warns, _ = sql_er.ddl_to_table(DDL)
    rels = {(r[0], r[5]): r[6:] for r in (l.split("\t") for l in text.split("\n")[1:]) if r[5]}
    assert rels[("customers", "orders")] == ["1対多", "customer_id"]              # NOT NULL
    assert rels[("coupons", "orders")] == ["0または1対多", "coupon_id"]             # NULL を許す
    assert rels[("orders", "order_items")][0] == "1対多"
    assert any("coupons" in w for w in warns)                                      # 参照先が無いことを知らせる


def test_ddl_から_er図コードまで通る():
    text, warns, _ = sql_er.ddl_to_table(DDL)
    rows = [l.split("\t") for l in text.split("\n")[1:]]
    code, w = G2.er_diagram(rows, 0, 1, 2, 3, 4, 5, 6, 7)
    assert code.startswith("erDiagram") and w == []
    assert "NUMERIC(10_2)" in code or "NUMERIC(10,2)" not in code                   # 型の文字を、Mermaid が読める形にする
    only_keys, _ = G2.er_diagram(rows, 0, 1, 2, 3, 4, 5, 6, 7, "TB", {"attr_mode": "keys"})
    assert "total" not in only_keys and "int" not in only_keys.lower().replace("customer_id", "") or "id PK" in only_keys
    none, _ = G2.er_diagram(rows, 0, 1, 2, 3, 4, 5, 6, 7, "TB", {"attr_mode": "none"})
    assert " PK" not in none and "||--" in none


def test_ddl_unique_な外部キーは_1対0または1():
    text, _, _ = sql_er.ddl_to_table("CREATE TABLE a (id INT PRIMARY KEY); CREATE TABLE b (id INT PRIMARY KEY, a_id INT NOT NULL UNIQUE REFERENCES a(id));")
    assert any(l.split("\t")[6:7] == ["1対0または1"] for l in text.split("\n")[1:] if l.split("\t")[5])


def test_ddlが読めなければ警告():
    text, warns, n = sql_er.ddl_to_table("SELECT 1;")
    assert n == 0 and text == "" and warns
