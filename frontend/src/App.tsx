import { BrowserRouter, Route, Routes } from "react-router";
import Layout from "@/components/Layout";
import Cart from "./pages/Cart";
import Login from "./pages/Login";
import OrderList from "./pages/OrderList";
import PostDetail from "./pages/PostDetail";
import PostList from "./pages/PostList";
import ProductList from "./pages/ProductList";

function App() {
    return (
        <BrowserRouter>
            <Layout>
                <Routes>
                    <Route path="/" element={<PostList />} />
                    <Route path="/posts/:postId" element={<PostDetail />} />
                    <Route path="/products" element={<ProductList />} />
                    <Route path="/cart" element={<Cart />} />
                    <Route path="/orders" element={<OrderList />} />
                    <Route path="/login" element={<Login />} />
                </Routes>
            </Layout>
        </BrowserRouter>
    );
}

export default App;
