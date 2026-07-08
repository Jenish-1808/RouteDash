
export const getAccessToken = () => {
    return localStorage.getItem("access");
  };
  
  export const getRefreshToken = () => {
    return localStorage.getItem("refresh");
  };
  
  export const setTokens = (access, refresh) => {
    localStorage.setItem("access", access);
    localStorage.setItem("refresh", refresh);
  };
  
  export const removeTokens = () => {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
  };
  
  export const isAuthenticated = () => {
    return !!getAccessToken();
  };