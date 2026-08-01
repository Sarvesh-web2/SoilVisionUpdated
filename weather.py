#!/usr/bin/env python3
import os
import sys
import requests
import json
import webbrowser

def get_weather_onecall(api_key, lat, lon, units='metric', exclude=None):
    url = 'https://api.openweathermap.org/data/3.0/onecall'
    params = {'lat': lat, 'lon': lon, 'appid': api_key, 'units': units}
    if exclude:
        params['exclude'] = exclude
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    return r.json()

def get_current_weather(api_key, lat, lon, units='metric'):
    url = 'https://api.openweathermap.org/data/2.5/weather'
    params = {'lat': lat, 'lon': lon, 'appid': api_key, 'units': units}
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    return r.json()

def format_weather(data):
    out = {}
    if 'current' in data:
        c = data['current']
        out['datetime'] = c.get('dt')
        out['temp'] = c.get('temp')
        out['feels_like'] = c.get('feels_like')
        out['humidity'] = c.get('humidity')
        out['pressure'] = c.get('pressure')
        out['wind_speed'] = c.get('wind_speed') or c.get('wind', {}).get('speed')
        out['wind_deg'] = c.get('wind_deg') or c.get('wind', {}).get('deg')
        out['weather'] = c.get('weather', [{}])[0].get('description')
        out['clouds'] = c.get('clouds')
        out['visibility'] = c.get('visibility')
        out['uvi'] = c.get('uvi')
        out['rain_1h'] = c.get('rain', {}).get('1h', 0)
        out['snow_1h'] = c.get('snow', {}).get('1h', 0)
    else:
        out['temp'] = data.get('main', {}).get('temp')
        out['feels_like'] = data.get('main', {}).get('feels_like')
        out['humidity'] = data.get('main', {}).get('humidity')
        out['pressure'] = data.get('main', {}).get('pressure')
        out['wind_speed'] = data.get('wind', {}).get('speed')
        out['wind_deg'] = data.get('wind', {}).get('deg')
        out['weather'] = data.get('weather', [{}])[0].get('description')
        out['clouds'] = data.get('clouds', {}).get('all')
        out['visibility'] = data.get('visibility')
    return out

def get_real_time_gps():
    print("Opening browser for GPS")
    html = '''
    <!DOCTYPE html>
    <html><body style="font-family:Arial;padding:20px;">
    <h2>Click ALLOW - Copy GPS</h2>
    <button onclick="getLocation()">Get Location</button>
    <p id="coords" style="font-size:24px;color:blue;"></p>
    <script>
    function getLocation() {
        navigator.geolocation.getCurrentPosition(showPos, showError);
    }
    function showPos(position) {
        var lat = position.coords.latitude;
        var lon = position.coords.longitude;
        document.getElementById("coords").innerHTML = lat.toFixed(6) + ", " + lon.toFixed(6);
        navigator.clipboard.writeText(lat + "," + lon);
        alert("GPS COPIED! Paste below.");
    }
    function showError() {
        document.getElementById("coords").innerHTML = "Location blocked";
    }
    </script></body></html>'''
    
    with open("gps.html", "w", encoding='utf-8') as f:
        f.write(html)
    webbrowser.open("file:///" + os.path.abspath("gps.html"))
    
    lat_lon = input("Paste GPS (lat,lon): ")
    lat, lon = map(float, lat_lon.split(','))
    return lat, lon

def main():
    print("SoilVision Weather")
    lat, lon = get_real_time_gps()
    print("Location: %.6f, %.6f" % (lat, lon))
    
    api_key = input("API Key: ")
    
    print("Fetching weather")
    try:
        data = get_weather_onecall(api_key, lat, lon)
        print("OneCall")
    except Exception as e:
        print("Using free API:", e)
        data = get_current_weather(api_key, lat, lon)
    
    out = format_weather(data)
    print("\n" + "="*40)
    print("WEATHER REPORT")
    print("="*40)
    print("Location: %.6f, %.6f" % (lat, lon))
    print("Temperature: %s°C" % out.get('temp'))
    print("Feels like: %s°C" % out.get('feels_like'))
    print("Humidity: %s%%" % out.get('humidity'))
    print("Pressure: %s hPa" % out.get('pressure'))
    print("Wind Speed: %s m/s" % out.get('wind_speed'))
    print("Wind Direction: %s°" % out.get('wind_deg'))
    print("Weather: %s" % out.get('weather'))
    print("Clouds: %s%%" % out.get('clouds'))
    print("Visibility: %.1f km" % (out.get('visibility',0)/1000))
    
    if out.get('uvi'):
        print("UV Index: %s" % out.get('uvi'))
    if out.get('rain_1h'):
        print("Rain (1h): %s mm" % out.get('rain_1h'))
    if out.get('snow_1h'):
        print("Snow (1h): %s mm" % out.get('snow_1h'))
    
    print("\nRAW DATA:")
    print(json.dumps(out, indent=2))

if __name__ == "__main__":
    main()
