import { index, route } from "@react-router/dev/routes";

export default [
  index("./home.tsx"),
  route("login", "./pages/Login.tsx"),
  route("dashboard", "./pages/Dashboard.tsx"),
  route("products/:pid", "./product.tsx"),
];