package main

import (
	"fmt"
	"github.com/goccy/go-httpbin/v2/httpbin"
	"github.com/refraction-networking/utls"
)

func main() {
	client := httpbin.NewClient(
		httpbin.WithTLSConfig(&utls.Config{
			ServerName: "tls.peet.ws",
		}),
		httpbin.WithClientHello(utls.IOS_15_6), // 匹配 iOS 26.2 指纹
		httpbin.WithUserAgent("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.2 Mobile/15E148 Safari/604.1"),
	)

	resp, _ := client.Get("https://tls.peet.ws/api/all")
	fmt.Println(resp.JSON())
}
