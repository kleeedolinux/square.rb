#!/usr/bin/env ruby
# Sample Ruby script for Square.rb

puts "Hello from Square.rb!"
puts "Ruby version: #{RUBY_VERSION}"
puts "Platform: #{RUBY_PLATFORM}"

# Demonstrate some Ruby features
class Greeter
  def initialize(name)
    @name = name
  end
  
  def greet
    puts "Hello, #{@name}!"
  end
  
  def self.info
    puts "This is a Ruby class running through Square.rb"
  end
end

# Create and use the greeter
greeter = Greeter.new("SquareCloud User")
greeter.greet
Greeter.info

# Show environment info
puts "\nEnvironment Information:"
puts "Current directory: #{Dir.pwd}"
puts "Ruby executable: #{RbConfig.ruby}"
puts "Load path: #{$LOAD_PATH[0..2].join(', ')}..."

# Simple math and string operations
puts "\nSome calculations:"
puts "2 + 2 = #{2 + 2}"
puts "Square of 5 = #{5 ** 2}"
puts "Random number: #{rand(100)}"

puts "\nSquare.rb is working perfectly!"