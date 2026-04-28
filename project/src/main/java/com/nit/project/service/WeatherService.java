package com.nit.project.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.util.zip.GZIPInputStream;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.zip.GZIPInputStream;

@Service
public class WeatherService {

    @Value("${qweather.api.key}")
    private String apiKey;

    @Value("${qweather.api.host}")
    private String apiHost;

    private final ObjectMapper mapper = new ObjectMapper();

    /**
     * 根据城市名获取7天天气预报
     */
    public Map<String, Object> getForecast(String city) {
        try {
            // 1. 城市名 -> Location ID
            String locationId = getLocationId(city);
            if (locationId == null) {
                return Map.of("success", false, "message", "未找到城市: " + city);
            }

            // 2. 调用7天预报API
            String urlStr = "https://" + apiHost + "/v7/weather/7d?location=" + locationId;
            String json = httpGet(urlStr);
            JsonNode root = mapper.readTree(json);

            if (!"200".equals(root.path("code").asText())) {
                return Map.of("success", false, "message", "天气API返回错误: " + root.path("code").asText());
            }

            // 3. 解析预报数据
            List<Map<String, Object>> dailyList = new ArrayList<>();
            for (JsonNode day : root.path("daily")) {
                dailyList.add(Map.of(
                    "date", day.path("fxDate").asText(),
                    "week", getWeekDay(day.path("fxDate").asText()),
                    "tempMax", day.path("tempMax").asText(),
                    "tempMin", day.path("tempMin").asText(),
                    "textDay", day.path("textDay").asText(),
                    "iconDay", day.path("iconDay").asText(),
                    "windDirDay", day.path("windDirDay").asText(),
                    "windScaleDay", day.path("windScaleDay").asText()
                ));
            }

            return Map.of("success", true, "data", dailyList, "city", city);

        } catch (Exception e) {
            return Map.of("success", false, "message", "天气服务异常: " + e.getMessage());
        }
    }

    /**
     * 城市名  -> Location ID（和风GeoAPI）
     */
    private String getLocationId(String city) throws Exception {
        String encoded = URLEncoder.encode(city, StandardCharsets.UTF_8);
        String urlStr = "https://" + apiHost + "/geo/v2/city/lookup?location=" + encoded;
        String json = httpGet(urlStr);
        JsonNode root = mapper.readTree(json);

        if ("200".equals(root.path("code").asText())) {
            JsonNode loc = root.path("location");
            if (loc.isArray() && loc.size() > 0) {
                return loc.get(0).path("id").asText();
            }
        }
        return null;
    }

    private String httpGet(String urlStr) throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(urlStr).openConnection();
        conn.setRequestMethod("GET");
        conn.setConnectTimeout(5000);
        conn.setReadTimeout(5000);
        // 和风天气 API Key 认证：通过 Header 传递
        conn.setRequestProperty("X-QW-Api-Key", apiKey);
        conn.setRequestProperty("Accept-Encoding", "gzip");
        // 处理 Gzip 压缩响应
        InputStream rawIn = conn.getInputStream();
        String contentEncoding = conn.getContentEncoding();
        if ("gzip".equalsIgnoreCase(contentEncoding)) {
            rawIn = new GZIPInputStream(rawIn);
        }
        try (BufferedReader br = new BufferedReader(
                new InputStreamReader(rawIn, StandardCharsets.UTF_8))) {
            StringBuilder sb = new StringBuilder();
            String line;
            while ((line = br.readLine()) != null) sb.append(line);
            return sb.toString();
        }
    }

    private String getWeekDay(String dateStr) {
        try {
            java.time.LocalDate date = java.time.LocalDate.parse(dateStr);
            String[] weeks = {"周日", "周一", "周二", "周三", "周四", "周五", "周六"};
            return weeks[date.getDayOfWeek().getValue() % 7];
        } catch (Exception e) {
            return "";
        }
    }
}
