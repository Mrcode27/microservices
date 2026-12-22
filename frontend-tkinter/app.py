"""
Group 12 – Microservices Shop: Tkinter desktop front end
---------------------------------------------------------
A desktop client for the microservices (Product, Order, Customer, Review).
Their addresses are set in api_client.py or with the environment variables
PRODUCT_SERVICE_URL, ORDER_SERVICE_URL, CUSTOMER_SERVICE_URL and REVIEW_SERVICE_URL.

Run:  python app.py   (start the services first)

Every network call runs in a background thread so the window never freezes,
even when a service is slow or down.
"""
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import api_client as api

REFRESH_EVERY_MS = 5000


def rid(item, key):
    """Id of a record: the given key (p_id / c_id), or plain 'id' as Spring Boot sends by default."""
    return item.get(key, item.get("id"))


class ShopApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Group 12 – Microservices Shop")
        self.geometry("940x580")
        self.minsize(760, 460)

        self._results = queue.Queue()
        self._customers = []
        self._products = []
        self._reviews = []

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Treeview", rowheight=24)
        style.configure("Title.TLabel", font=("TkDefaultFont", 14, "bold"))
        style.configure("Hint.TLabel", foreground="#5b6577")

        header = ttk.Frame(self, padding=(12, 10, 12, 0))
        header.pack(fill="x")
        ttk.Label(header, text="Group 12 – Microservices Shop", style="Title.TLabel").pack(side="left")
        ttk.Button(header, text="⟳ Refresh", command=self.refresh_all).pack(side="right")

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=12, pady=10)
        notebook.add(self._build_orders_tab(notebook), text="  Orders  ")
        notebook.add(self._build_products_tab(notebook), text="  Products  ")
        notebook.add(self._build_customers_tab(notebook), text="  Customers  ")
        notebook.add(self._build_reviews_tab(notebook), text="  Reviews  ")
        notebook.add(self._build_services_tab(notebook), text="  Services  ")

        self.status = tk.StringVar(value="Connecting to services…")
        ttk.Label(self, textvariable=self.status, relief="sunken", anchor="w",
                  padding=(8, 3)).pack(fill="x", side="bottom")

        self.after(100, self._poll_results)
        self.refresh_all()
        self.check_services()
        self.after(REFRESH_EVERY_MS, self._auto_refresh)

    # ------------------------------------------------------------------
    # Background work: run `task` in a thread, then `on_success(result)`
    # back on the Tkinter thread (Tkinter is not thread-safe).
    # ------------------------------------------------------------------
    def run_async(self, task, on_success, show_errors=True):
        def worker():
            try:
                self._results.put((on_success, task(), None, show_errors))
            except api.ApiError as error:
                self._results.put((on_success, None, error, show_errors))
            except Exception as error:  # e.g. a missing JSON field: report it instead of dying silently
                self._results.put((on_success, None, api.ApiError(f"Unexpected response: {error!r}"),
                                   show_errors))

        threading.Thread(target=worker, daemon=True).start()

    def _poll_results(self):
        while not self._results.empty():
            on_success, result, error, show_errors = self._results.get()
            if error:
                self.status.set(f"⚠ {error}")
                if show_errors:
                    messagebox.showerror("Service error", str(error), parent=self)
            else:
                try:
                    on_success(result)
                except Exception as exc:  # keep the polling loop alive whatever the data looks like
                    self.status.set(f"⚠ Unexpected data from a service: {exc!r}")
        self.after(100, self._poll_results)

    def _auto_refresh(self):
        self.refresh_all(quiet=True)
        self.after(REFRESH_EVERY_MS, self._auto_refresh)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _make_table(parent, columns):
        """columns: list of (key, heading, width, anchor)."""
        frame = ttk.Frame(parent)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", selectmode="browse")
        for key, heading, width, anchor in columns:
            tree.heading(key, text=heading, anchor=anchor)
            tree.column(key, width=width, anchor=anchor, stretch=key != "id")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return frame, tree

    @staticmethod
    def _fill_table(tree, rows):
        selected = tree.selection()
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", iid=str(row[0]), values=row)
        still_there = [iid for iid in selected if tree.exists(iid)]
        if still_there:
            tree.selection_set(still_there)

    @staticmethod
    def _entry(parent, label, width):
        ttk.Label(parent, text=label).pack(side="left", padx=(0, 4))
        var = tk.StringVar()
        ttk.Entry(parent, textvariable=var, width=width).pack(side="left", padx=(0, 12))
        return var

    # ------------------------------------------------------------------
    # Orders tab  (Order Service, which itself calls the two others)
    # ------------------------------------------------------------------
    def _build_orders_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)

        form = ttk.LabelFrame(tab, text=" Place an order ", padding=10)
        form.pack(fill="x")
        ttk.Label(form, text="Customer").pack(side="left", padx=(0, 4))
        self.order_customer = ttk.Combobox(form, state="readonly", width=24)
        self.order_customer.pack(side="left", padx=(0, 12))
        ttk.Label(form, text="Product").pack(side="left", padx=(0, 4))
        self.order_product = ttk.Combobox(form, state="readonly", width=26)
        self.order_product.pack(side="left", padx=(0, 12))
        ttk.Label(form, text="Qty").pack(side="left", padx=(0, 4))
        self.order_qty = tk.StringVar(value="1")
        ttk.Spinbox(form, from_=1, to=999, textvariable=self.order_qty, width=5).pack(side="left", padx=(0, 12))
        ttk.Button(form, text="Place order", command=self.place_order).pack(side="left")

        ttk.Label(tab, text=f"Order Service ({api.ORDER_SERVICE_URL}) checks the customer with the "
                            "Customer Service and reserves stockQuantity with the Product Service.",
                  style="Hint.TLabel").pack(anchor="w", pady=(10, 4))

        table, self.orders_tree = self._make_table(tab, [
            ("id", "#", 40, "center"), ("customer", "Customer", 150, "w"),
            ("product", "Product", 150, "w"), ("qty", "Qty", 50, "e"),
            ("price", "Unit price (EUR)", 110, "e"), ("total", "Total (EUR)", 100, "e"),
            ("status", "Status", 100, "center"),
        ])
        table.pack(fill="both", expand=True)
        self.orders_tree.tag_configure("CANCELLED", foreground="#9aa1ad")

        actions = ttk.Frame(tab)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Cancel selected order", command=self.cancel_order).pack(side="right")
        return tab

    def place_order(self):
        c_index, p_index = self.order_customer.current(), self.order_product.current()
        if c_index < 0 or p_index < 0:
            messagebox.showwarning("Missing data", "Choose a customer and a product.", parent=self)
            return
        try:
            quantity = int(self.order_qty.get())
            if quantity < 1:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid quantity", "Quantity must be a whole number ≥ 1.", parent=self)
            return
        customer_id = rid(self._customers[c_index], "c_id")
        product_id = rid(self._products[p_index], "p_id")

        def done(order):
            self.status.set(f"✔ Order #{order['id']} confirmed for {order['customerName']}: "
                            f"{order['total']:.2f} EUR")
            self.refresh_all(quiet=True)

        self.run_async(lambda: api.create_order(customer_id, product_id, quantity), done)

    def cancel_order(self):
        selected = self.orders_tree.selection()
        if not selected:
            messagebox.showinfo("Cancel order", "Select an order in the list first.", parent=self)
            return
        order_id = int(selected[0])
        if not messagebox.askyesno("Cancel order", f"Cancel order #{order_id}?\n"
                                   "The stockQuantity will be returned to the Product Service.", parent=self):
            return

        def done(order):
            self.status.set(f"✔ Order #{order['id']} cancelled, stockQuantity returned")
            self.refresh_all(quiet=True)

        self.run_async(lambda: api.cancel_order(order_id), done)

    # ------------------------------------------------------------------
    # Products tab  (Product Service)
    # ------------------------------------------------------------------
    def _build_products_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        form = ttk.LabelFrame(tab, text=" Add a product ", padding=10)
        form.pack(fill="x")
        self.p_name = self._entry(form, "Name", 24)
        self.p_price = self._entry(form, "Price (EUR)", 10)
        self.p_stock = self._entry(form, "Stock", 8)
        ttk.Button(form, text="Add product", command=self.add_product).pack(side="left")

        ttk.Label(tab, text=f"Data owned by the Product Service ({api.PRODUCT_SERVICE_URL}).",
                  style="Hint.TLabel").pack(anchor="w", pady=(10, 4))
        table, self.products_tree = self._make_table(tab, [
            ("id", "ID", 50, "center"), ("name", "Name", 300, "w"),
            ("price", "Price (EUR)", 120, "e"), ("stockQuantity", "Stock", 100, "e"),
        ])
        table.pack(fill="both", expand=True)
        return tab

    def add_product(self):
        name = self.p_name.get().strip()
        try:
            price = float(self.p_price.get().replace(",", "."))
            stock = int(self.p_stock.get())
        except ValueError:
            messagebox.showwarning("Invalid data", "Price must be a number and stock a whole number.",
                                   parent=self)
            return
        if not name or price < 0 or stock < 0:
            messagebox.showwarning("Invalid data", "Enter a name, and a price and stock that are not negative.",
                                   parent=self)
            return

        def done(product):
            self.status.set(f"✔ Product '{product['name']}' added (id {rid(product, 'p_id')})")
            for var in (self.p_name, self.p_price, self.p_stock):
                var.set("")
            self.refresh_all(quiet=True)

        self.run_async(lambda: api.create_product(name, price, stock), done)

    # ------------------------------------------------------------------
    # Customers tab  (Customer Service)
    # ------------------------------------------------------------------
    def _build_customers_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        form = ttk.LabelFrame(tab, text=" Add a customer ", padding=10)
        form.pack(fill="x")
        self.c_name = self._entry(form, "Name", 26)
        self.c_email = self._entry(form, "Email", 30)
        ttk.Button(form, text="Add customer", command=self.add_customer).pack(side="left")

        ttk.Label(tab, text=f"Data owned by the Customer Service ({api.CUSTOMER_SERVICE_URL}).",
                  style="Hint.TLabel").pack(anchor="w", pady=(10, 4))
        table, self.customers_tree = self._make_table(tab, [
            ("id", "ID", 50, "center"), ("name", "Name", 260, "w"), ("email", "Email", 300, "w"),
        ])
        table.pack(fill="both", expand=True)
        return tab

    def add_customer(self):
        name, email = self.c_name.get().strip(), self.c_email.get().strip()
        if not name or "@" not in email:
            messagebox.showwarning("Invalid data", "Enter a name and a valid email address.", parent=self)
            return

        def done(customer):
            self.status.set(f"✔ Customer '{customer['name']}' added (id {rid(customer, 'c_id')})")
            self.c_name.set("")
            self.c_email.set("")
            self.refresh_all(quiet=True)

        self.run_async(lambda: api.create_customer(name, email), done)

    # ------------------------------------------------------------------
    # Reviews tab  (Review Service: Flask + SQLite in Docker)
    # ------------------------------------------------------------------
    def _build_reviews_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        form = ttk.LabelFrame(tab, text=" Write a review ", padding=10)
        form.pack(fill="x")
        ttk.Label(form, text="Product").pack(side="left", padx=(0, 4))
        self.review_product = ttk.Combobox(form, state="readonly", width=20)
        self.review_product.pack(side="left", padx=(0, 12))
        ttk.Label(form, text="Customer").pack(side="left", padx=(0, 4))
        self.review_customer = ttk.Combobox(form, state="readonly", width=18)
        self.review_customer.pack(side="left", padx=(0, 12))
        ttk.Label(form, text="Rating").pack(side="left", padx=(0, 4))
        self.review_rating = tk.StringVar(value="5")
        ttk.Spinbox(form, from_=1, to=5, textvariable=self.review_rating, width=3).pack(side="left", padx=(0, 12))
        self.review_comment = self._entry(form, "Comment", 24)
        ttk.Button(form, text="Add review", command=self.add_review).pack(side="left")

        ttk.Label(tab, text=f"Data owned by the Review Service ({api.REVIEW_SERVICE_URL}), "
                            "which checks the product with the Product Service.",
                  style="Hint.TLabel").pack(anchor="w", pady=(10, 4))
        table, self.reviews_tree = self._make_table(tab, [
            ("id", "#", 40, "center"), ("product", "Product", 160, "w"),
            ("customer", "Customer", 140, "w"), ("rating", "Rating", 70, "center"),
            ("comment", "Comment", 280, "w"), ("date", "Date", 130, "center"),
        ])
        table.pack(fill="both", expand=True)
        actions = ttk.Frame(tab)
        actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="Delete selected review", command=self.delete_review).pack(side="right")
        return tab

    def add_review(self):
        p_index, c_index = self.review_product.current(), self.review_customer.current()
        if p_index < 0 or c_index < 0:
            messagebox.showwarning("Missing data", "Choose a product and a customer.", parent=self)
            return
        try:
            rating = int(self.review_rating.get())
            if not 1 <= rating <= 5:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid rating", "Rating must be a whole number from 1 to 5.", parent=self)
            return
        product_id = rid(self._products[p_index], "p_id")
        customer_id = rid(self._customers[c_index], "c_id")
        comment = self.review_comment.get().strip()

        def done(review):
            self.status.set(f"✔ Review #{review['id']} added")
            self.review_comment.set("")
            self.refresh_all(quiet=True)

        self.run_async(lambda: api.create_review(product_id, customer_id, rating, comment), done)

    def delete_review(self):
        selected = self.reviews_tree.selection()
        if not selected:
            messagebox.showinfo("Delete review", "Select a review in the list first.", parent=self)
            return
        review_id = int(selected[0])
        if not messagebox.askyesno("Delete review", f"Delete review #{review_id}?", parent=self):
            return

        def done(_result):
            self.status.set(f"✔ Review #{review_id} deleted")
            self.refresh_all(quiet=True)

        self.run_async(lambda: api.delete_review(review_id), done)

    def _fill_reviews(self, reviews):
        names = {rid(c, "c_id"): c["name"] for c in self._customers}
        self._fill_table(self.reviews_tree, [
            (r["id"], r.get("product_name") or f"#{r['product_id']}",
             names.get(r["customer_id"], f"#{r['customer_id']}"),
             "★" * r["rating"], r.get("comment") or "", (r.get("created_at") or "")[:16])
            for r in reviews])

    # ------------------------------------------------------------------
    # Services tab  (health checks)
    # ------------------------------------------------------------------
    def _build_services_tab(self, notebook):
        tab = ttk.Frame(notebook, padding=10)
        ttk.Label(tab, text=f"Each microservice exposes a health endpoint ({api.HEALTH_PATH}).",
                  style="Hint.TLabel").pack(anchor="w", pady=(0, 6))
        table, self.services_tree = self._make_table(tab, [
            ("id", "Service", 180, "w"), ("url", "URL", 300, "w"), ("status", "Status", 100, "center"),
        ])
        table.pack(fill="both", expand=True)
        self.services_tree.tag_configure("UP", foreground="#1d7a46")
        self.services_tree.tag_configure("DOWN", foreground="#b3261e")
        ttk.Button(tab, text="Check services", command=self.check_services).pack(anchor="e", pady=(8, 0))
        return tab

    def check_services(self):
        def done(rows):
            tree = self.services_tree
            tree.delete(*tree.get_children())
            for name, url, state in rows:
                tree.insert("", "end", values=(name, url, ("● " + state)), tags=(state,))
            down = [name for name, _, state in rows if state == "DOWN"]
            self.status.set(f"⚠ Not reachable: {', '.join(down)}" if down else "✔ All services are UP")

        self.run_async(api.service_status, done)

    # ------------------------------------------------------------------
    # Load data from all three services
    # ------------------------------------------------------------------
    def refresh_all(self, quiet=False):
        def load():
            data, errors = {}, []
            for key, fetch in (("products", api.list_products),
                               ("customers", api.list_customers),
                               ("orders", api.list_orders),
                               ("reviews", api.list_reviews)):
                try:
                    data[key] = fetch()
                except api.ApiError as error:
                    data[key] = None  # keep what is on screen for a service that is down
                    errors.append(str(error))
            return data, errors

        def done(result):
            data, errors = result
            if data["products"] is not None:
                self._products = data["products"]
                self._fill_table(self.products_tree, [
                    (rid(p, "p_id"), p["name"], f"{p['price']:.2f}", p["stockQuantity"])
                    for p in self._products])
                self._set_choices(self.order_product,
                                  [f"{p['name']} – {p['price']:.2f} EUR ({p['stockQuantity']} left)"
                                   for p in self._products])
                self._set_choices(self.review_product, [p["name"] for p in self._products])
            if data["customers"] is not None:
                self._customers = data["customers"]
                self._fill_table(self.customers_tree, [
                    (rid(c, "c_id"), c["name"], c["email"]) for c in self._customers])
                self._set_choices(self.order_customer, [c["name"] for c in self._customers])
                self._set_choices(self.review_customer, [c["name"] for c in self._customers])
            if data["orders"] is not None:
                self._fill_orders(data["orders"])
            if data["reviews"] is not None:
                self._reviews = data["reviews"]
                self._fill_reviews(self._reviews)
            if errors:
                self.status.set("⚠ " + " | ".join(errors))
            elif not quiet:
                self.status.set("✔ Data loaded from all services")

        self.run_async(load, done, show_errors=False)

    def _fill_orders(self, orders):
        tree = self.orders_tree
        selected = tree.selection()
        tree.delete(*tree.get_children())
        for o in orders:
            tree.insert("", "end", iid=str(o["id"]), tags=(o["status"],), values=(
                o["id"], o["customerName"], o["productName"], o["quantity"],
                f"{o['unitPrice']:.2f}", f"{o['total']:.2f}", o["status"]))
        if selected and tree.exists(selected[0]):
            tree.selection_set(selected[0])

    @staticmethod
    def _set_choices(combo, values):
        index = combo.current()
        combo["values"] = values
        if values:
            combo.current(index if 0 <= index < len(values) else 0)


if __name__ == "__main__":
    ShopApp().mainloop()
