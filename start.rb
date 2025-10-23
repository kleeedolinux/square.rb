#!/usr/bin/env ruby
# Square.rb Default Start Script
# This script runs automatically when no script is specified

puts "=" * 50
puts "Square.rb - Ruby Runtime for SquareCloud"
puts "=" * 50

# Load environment variables from .env if it exists
if File.exist?('.env')
  puts "Loading environment variables from .env file..."
  File.readlines('.env').each do |line|
    line = line.strip
    next if line.empty? || line.start_with?('#')
    
    if line.include?('=')
      key, value = line.split('=', 2)
      ENV[key.strip] = value.strip.gsub(/^["']|["']$/, '')
    end
  end
  puts "Environment loaded successfully!"
else
  puts "No .env file found, using system environment"
end

puts "\nRuby Environment:"
puts "- Version: #{RUBY_VERSION}"
puts "- Platform: #{RUBY_PLATFORM}"
puts "- Engine: #{defined?(RUBY_ENGINE) ? RUBY_ENGINE : 'ruby'}"

puts "\nSquare.rb Status:"
puts "- Working Directory: #{Dir.pwd}"
puts "- Ruby Executable: #{RbConfig.ruby}"
puts "- Load Path: #{$LOAD_PATH.length} paths loaded"

# Check for gems
begin
  require 'json'
  puts "- JSON gem: Available"
rescue LoadError
  puts "- JSON gem: Not available"
end

# Simple demo
puts "\n" + "=" * 50
puts "Demo: Current Time and Math"
puts "=" * 50
puts "Current Time: #{Time.now}"
puts "Random Number: #{rand(1000)}"
puts "Math Test: 2^10 = #{2**10}"

# Environment variables demo
puts "\nEnvironment Variables:"
ENV.each do |key, value|
  if key.start_with?('SQUARE_') || key.start_with?('RUBY_')
    puts "- #{key}: #{value}"
  end
end

puts "\n" + "=" * 50
puts "Square.rb is ready! Create your own start.rb to customize."
puts "=" * 50