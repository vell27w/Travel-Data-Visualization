package com.nit.project.controller;

import com.nit.project.service.WeatherService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/weather")
@CrossOrigin(origins = "*")
public class WeatherController {

    private final WeatherService weatherService;

    public WeatherController(WeatherService weatherService) {
        this.weatherService = weatherService;
    }

    @GetMapping("/forecast")
    public ResponseEntity<Map<String, Object>> forecast(@RequestParam String city) {
        Map<String, Object> result = weatherService.getForecast(city);
        return ResponseEntity.ok(result);
    }
}
