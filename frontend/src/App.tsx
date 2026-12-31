import { BrowserRouter, Route, Routes } from "react-router";
import Layout from "@/components/Layout";
import Cart from "./pages/Cart";
import Clock from "./pages/Clock";
import Login from "./pages/Login";
import OrderList from "./pages/OrderList";
import PostDetail from "./pages/PostDetail";
import PostList from "./pages/PostList";
import ProductList from "./pages/ProductList";
import CountDown from "./pages/lab/Countdown";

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
                    <Route path="/clock" element={<Clock />} />
                    <Route path="/login" element={<Login />} />
                    <Route path="/lab/countdown" element={<CountDown />} />
                </Routes>
            </Layout>
        </BrowserRouter>
    );
}

export default App;
